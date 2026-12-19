from datetime import datetime, timezone
from pathlib import Path

import cv2
import joblib
import pandas as pd
from sqlalchemy.orm import Session

from merchant_protection.models import PaymentRecord
from merchant_protection.services.guna_ocr_service import (
    extract_payment_data,
    _extract_transaction_id,
)
from merchant_protection.services.guna_image_security_service import (
    analyze_image_security,
)

_ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "ml" / "screenshot" / "artifacts"
_SCREENSHOT_MODEL = None
_SCREENSHOT_FEATURES = None


def _load_screenshot_model():
    global _SCREENSHOT_MODEL, _SCREENSHOT_FEATURES
    if _SCREENSHOT_MODEL is not None:
        return _SCREENSHOT_MODEL, _SCREENSHOT_FEATURES
    model_path = _ARTIFACT_DIR / "screenshot_risk_model.pkl"
    feat_path = _ARTIFACT_DIR / "feature_names.pkl"
    if model_path.exists() and feat_path.exists():
        try:
            _SCREENSHOT_MODEL = joblib.load(model_path)
            _SCREENSHOT_FEATURES = joblib.load(feat_path)
        except Exception:
            _SCREENSHOT_MODEL = None
            _SCREENSHOT_FEATURES = None
    return _SCREENSHOT_MODEL, _SCREENSHOT_FEATURES


def _predict_screenshot_ml(
    image_path: Path | None,
    ocr_result: dict | None,
    fields: dict,
    missing_fields: list,
    record,
    mismatches: list,
    image_security: dict,
) -> dict:
    model, feature_names = _load_screenshot_model()
    if model is None or not feature_names:
        return {"model_loaded": False}

    metrics = image_security.get("metrics", {})
    res_str = str(metrics.get("resolution", "0x0"))
    w, h = (int(x) for x in res_str.split("x")) if "x" in res_str else (0, 0)
    blur_var = 0.0
    if image_path and Path(image_path).exists():
        img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        if img is not None:
            blur_var = float(cv2.Laplacian(img, cv2.CV_64F).var())

    trusted_status = str(record.payment_status).strip().upper() if record is not None else ""
    feature_row = {
        "ocr_success": int(bool(ocr_result and ocr_result.get("success"))),
        "missing_field_count": len(missing_fields),
        "has_amount": int(fields.get("amount") is not None),
        "has_receiver": int(bool(fields.get("receiver_upi_id"))),
        "has_reference": int(bool(fields.get("transaction_id"))),
        "has_status": int(bool(fields.get("payment_status"))),
        "trusted_record_found": int(record is not None),
        "amount_mismatch": int("amount" in mismatches),
        "receiver_mismatch": int("receiver_upi_id" in mismatches),
        "status_mismatch": int("payment_status" in mismatches),
        "trusted_status_failed": int(trusted_status == "FAILED"),
        "trusted_status_pending": int(trusted_status == "PENDING"),
        "ela95_ratio": float(metrics.get("ela95_ratio", 0.0)),
        "ela95_max_tile": float(metrics.get("ela95_max_tile", 0.0)),
        "noise_ratio": float(metrics.get("noise_ratio", 0.0)),
        "box_seams": int(metrics.get("suspicious_box_corners", 0)),
        "editing_software_hit": int(bool(metrics.get("editing_software_detected"))),
        "low_resolution": int(w < 320 or h < 400),
        "blur_variance": round(blur_var, 2),
    }
    try:
        df = pd.DataFrame([{k: feature_row.get(k, 0) for k in feature_names}])
        probs = model.predict_proba(df)[0]
        classes = list(model.classes_)
        p_low = float(probs[classes.index(0)]) if 0 in classes else 0.0
        p_med = float(probs[classes.index(1)]) if 1 in classes else 0.0
        p_high = float(probs[classes.index(2)]) if 2 in classes else 0.0
        ml_score = round(p_med * 45.0 + p_high * 90.0, 2)
        pred_idx = int(classes[int(probs.argmax())])
        pred_label = ["LOW", "MEDIUM", "HIGH"][pred_idx]
        return {
            "model_loaded": True,
            "predicted_category": pred_label,
            "ml_score": ml_score,
            "probabilities": {
                "LOW": round(p_low, 4),
                "MEDIUM": round(p_med, 4),
                "HIGH": round(p_high, 4),
            },
        }
    except Exception:
        return {"model_loaded": False}

STATUS_ACTIONS = {
    "INCOMPLETE": "UPLOAD_A_CLEARER_SCREENSHOT",
    "NOT_FOUND": "CHECK_THE_PAYMENT_WITH_YOUR_PROVIDER",
    "FLAGGED_FOR_REVIEW": "REVIEW_MANUALLY_AND_CHECK_THE_TRUSTED_RECORD",
    "MISMATCH": "DO_NOT_ACCEPT_AS_PAID_UNTIL_VERIFIED",
    "FAILED": "DO_NOT_ACCEPT_FAILED_PAYMENT",
    "PENDING": "CHECK_THE_TRUSTED_PAYMENT_STATUS",
    "DUPLICATE_REFERENCE": "REVIEW_DUPLICATE_REFERENCE",
    "MATCHED_TO_RECORD": "MATCHED_TO_DEMO_RECORD_NOT_BANK_SETTLEMENT",
}


def _risk_level_from_score(score: float) -> str:
    if score >= 80.0:
        return "CRITICAL"
    if score >= 60.0:
        return "HIGH"
    if score >= 30.0:
        return "MEDIUM"
    return "LOW"


def _compute_payment_verification_risk(
    status: str,
    mismatches: list[str] | None = None,
) -> dict:
    mismatches = mismatches or []
    if status == "MATCHED_TO_RECORD":
        score = 10.0
    elif status == "INCOMPLETE":
        # Missing fields or OCR failure is uncertainty (MEDIUM), never proof of fraud.
        score = 35.0
    elif status == "PENDING":
        score = 45.0
    elif status == "NOT_FOUND":
        score = 50.0
    elif status == "FAILED":
        score = 75.0
    elif status == "MISMATCH":
        score = min(95.0, 65.0 + 15.0 * len(mismatches))
    elif status == "DUPLICATE_REFERENCE":
        score = 85.0
    elif status == "FLAGGED_FOR_REVIEW":
        score = 45.0
    else:
        score = 35.0

    return {
        "risk_score": score,
        "risk_level": _risk_level_from_score(score),
    }


def _parse_amount(value):
    if value is None:
        return None

    try:
        cleaned = str(value).replace(",", "").replace("₹", "").strip()
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def _parse_timestamp(value):
    if not value:
        return None

    value = str(value).strip()

    formats = [
        "%I:%M %p on %d %b %Y",
        "%d %b %Y, %I:%M %p",
        "%d %b %Y at %I:%M %p",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d/%m/%Y %I:%M %p",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def _normalize_timestamp(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def verify_payment_screenshot(
    db: Session,
    merchant_id: str,
    order=None,
    image_path: Path = None,
):
    ocr_result = extract_payment_data(str(image_path))
    fields = (ocr_result or {}).get("extracted_fields", {})
    raw_text = (ocr_result or {}).get("raw_text", "")
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # Extract the actual transaction ID. Do not substitute UTR.
    transaction_id = _extract_transaction_id(lines, raw_text)
    utr = fields.get("utr")
    if not transaction_id:
        transaction_id = utr

    amount = _parse_amount(fields.get("amount"))
    receiver_upi = fields.get("receiver_upi_id")
    timestamp = _parse_timestamp(fields.get("timestamp"))
    screenshot_status = str(
        fields.get("payment_status") or ""
    ).strip().upper()
    image_security = analyze_image_security(str(image_path))
    missing_fields = (ocr_result or {}).get("missing_fields", [])
    warnings = (ocr_result or {}).get("warnings", [])

    initial_payment_risk = _compute_payment_verification_risk("INCOMPLETE")
    combined_initial_score = max(
        initial_payment_risk["risk_score"],
        float(image_security["risk_score"]),
    )

    result = {
        "verification_status": "INCOMPLETE",
        "transaction_reference": transaction_id,
        "extracted_fields": {
            "amount": amount,
            "receiver_upi_id": receiver_upi.strip() if receiver_upi else None,
            "payment_timestamp": timestamp.isoformat() if timestamp else None,
            "payment_status": screenshot_status or None,
            "sender_upi_id": fields.get("sender_upi_id"),
            "utr": utr,
        },
        "matched_fields": [],
        "mismatched_fields": [],
        "ocr_missing_fields": missing_fields,
        "ocr_warnings": warnings,
        "image_security": image_security,
        "image_tampering_risk": {
            "risk_score": float(image_security["risk_score"]),
            "risk_level": image_security["risk_level"],
            "flagged_for_review": bool(image_security.get("flagged_for_review")),
        },
        "payment_verification_risk": initial_payment_risk,
        "risk_score": combined_initial_score,
        "risk_level": _risk_level_from_score(combined_initial_score),
        "reasons": [],
        "recommended_action": STATUS_ACTIONS["INCOMPLETE"],
        "payment_confirmation_status": "UNAVAILABLE",
        "payment_confirmation_message": (
            "This screenshot check cannot confirm bank settlement."
        ),
    }

    if not ocr_result or not ocr_result.get("success"):
        result["message"] = "Could not extract payment details from the screenshot."
        result["ocr_error"] = (
            ocr_result.get("error") if ocr_result else "OCR failed"
        )
        result["reasons"] = ["OCR could not read sufficient text from this image."]
        ml_assessment = _predict_screenshot_ml(
            image_path, ocr_result, fields, missing_fields, None, [], image_security
        )
        result["ml_assessment"] = ml_assessment
        if ml_assessment.get("model_loaded"):
            score = round(0.70 * float(result["risk_score"]) + 0.30 * float(ml_assessment["ml_score"]), 2)
            result["risk_score"] = score
            result["risk_level"] = _risk_level_from_score(score)
        return result

    if not transaction_id or amount is None or not receiver_upi or not timestamp or not screenshot_status:
        result["message"] = "Required payment details are missing or unreadable."
        result["reasons"] = [
            "One or more required payment fields could not be extracted."
        ]
        # Scale uncertainty with how many fields are missing rather than a flat constant.
        missing_count = max(1, len(missing_fields))
        inc_score = min(58.0, 30.0 + 4.0 * missing_count)
        payment_risk = {"risk_score": inc_score, "risk_level": _risk_level_from_score(inc_score)}
        ml_assessment = _predict_screenshot_ml(
            image_path, ocr_result, fields, missing_fields, None, [], image_security
        )
        result["ml_assessment"] = ml_assessment
        result["payment_verification_risk"] = payment_risk
        combined_score = max(inc_score, float(image_security["risk_score"]))
        if ml_assessment.get("model_loaded"):
            combined_score = round(0.70 * combined_score + 0.30 * float(ml_assessment["ml_score"]), 2)
        result["risk_score"] = combined_score
        result["risk_level"] = _risk_level_from_score(combined_score)
        return result

    record_query = db.query(PaymentRecord).filter(
        PaymentRecord.merchant_id == merchant_id,
        PaymentRecord.transaction_reference == transaction_id,
    )
    if order is not None:
        record_query = record_query.filter(PaymentRecord.order_id == order.order_id)
    record = record_query.first()

    if record is None:
        pre_mismatches = []
        if order is not None:
            if abs(amount - (order.expected_amount_paise / 100.0)) > 0.01:
                pre_mismatches.append("amount")
            if receiver_upi.strip().casefold() != order.receiver_upi_id.strip().casefold():
                pre_mismatches.append("receiver_upi_id")
        else:
            from merchant_protection.models import Merchant
            merchant_row = db.query(Merchant).filter_by(merchant_id=merchant_id).first()
            if merchant_row and receiver_upi.strip().casefold() != merchant_row.registered_upi_id.strip().casefold():
                pre_mismatches.append("receiver_upi_id")

        if pre_mismatches:
            result["verification_status"] = "MISMATCH"
            result["mismatched_fields"] = pre_mismatches
            result["message"] = "Screenshot details do not match the merchant/order details, and no trusted payment record was found."
            result["reasons"] = [
                f"Screenshot field does not match expected merchant/order details: {field}."
                for field in pre_mismatches
            ]
            payment_risk = _compute_payment_verification_risk("MISMATCH", pre_mismatches)
            ml_assessment = _predict_screenshot_ml(
                image_path, ocr_result, fields, missing_fields, None, pre_mismatches, image_security
            )
            result["ml_assessment"] = ml_assessment
            combined_score = max(payment_risk["risk_score"], float(image_security["risk_score"]))
            if ml_assessment.get("model_loaded"):
                combined_score = max(65.0, round(0.70 * combined_score + 0.30 * float(ml_assessment["ml_score"]), 2))
            result["payment_verification_risk"] = payment_risk
            result["risk_score"] = combined_score
            result["risk_level"] = _risk_level_from_score(combined_score)
            result["recommended_action"] = STATUS_ACTIONS["MISMATCH"]
            return result

        result["verification_status"] = "NOT_FOUND"
        result["message"] = "No matching trusted payment record was found."
        result["reasons"] = [
            "No trusted demo payment record matches this order and transaction reference."
        ]
        payment_risk = _compute_payment_verification_risk("NOT_FOUND")
        ml_assessment = _predict_screenshot_ml(
            image_path, ocr_result, fields, missing_fields, None, [], image_security
        )
        result["ml_assessment"] = ml_assessment
        combined_score = max(
            payment_risk["risk_score"],
            float(image_security["risk_score"]),
        )
        if ml_assessment.get("model_loaded"):
            combined_score = round(0.70 * combined_score + 0.30 * float(ml_assessment["ml_score"]), 2)
        result["payment_verification_risk"] = payment_risk
        result["risk_score"] = combined_score
        result["risk_level"] = _risk_level_from_score(combined_score)
        result["recommended_action"] = STATUS_ACTIONS["NOT_FOUND"]
        return result

    mismatches = []
    matched = []

    # Compare screenshot amount (rupees) with database amount (paise).
    trusted_amount = record.amount_paise / 100.0

    if abs(amount - trusted_amount) <= 0.01:
        matched.append("amount")
    else:
        mismatches.append("amount")

    if receiver_upi.strip().casefold() == record.receiver_upi_id.strip().casefold():
        matched.append("receiver_upi_id")
    else:
        mismatches.append("receiver_upi_id")

    trusted_timestamp = _normalize_timestamp(record.payment_timestamp)
    if abs((timestamp - trusted_timestamp).total_seconds()) <= 300:
        matched.append("payment_timestamp")
    else:
        mismatches.append("payment_timestamp")

    trusted_status = str(record.payment_status).strip().upper()
    if screenshot_status == trusted_status:
        matched.append("payment_status")
    else:
        mismatches.append("payment_status")

    result["matched_fields"] = matched
    result["mismatched_fields"] = mismatches
    result["reasons"] = [
        f"Screenshot field does not match the trusted demo record: {field}."
        for field in mismatches
    ]
    result["reasons"].extend(
        indicator["detail"] for indicator in image_security.get("indicators", [])
    )

    if trusted_status == "FAILED":
        result["verification_status"] = "FAILED"
        result["message"] = "The trusted payment record confirms that this payment failed."

    elif mismatches:
        result["verification_status"] = "MISMATCH"
        result["message"] = "One or more screenshot details do not match the trusted payment record."
        result["risk_score"] = max(image_security["risk_score"], 80)
        result["risk_level"] = "HIGH"

    elif image_security.get("flagged_for_review"):
        result["verification_status"] = "FLAGGED_FOR_REVIEW"
        result["message"] = "Image security checks flagged this screenshot for manual review."

    elif trusted_status == "PENDING":
        result["verification_status"] = "PENDING"
        result["message"] = "The matching trusted payment record is still pending."
        result["risk_score"] = max(image_security["risk_score"], 40)
        result["risk_level"] = "MEDIUM"

    elif trusted_status != "SUCCESS":
        result["verification_status"] = "MISMATCH"
        result["message"] = "The trusted payment record is not successful."
        result["risk_score"] = max(image_security["risk_score"], 80)
        result["risk_level"] = "HIGH"

    else:
        result["verification_status"] = "MATCHED_TO_RECORD"
        result["message"] = (
            "Screenshot details match the server-side payment record. "
            "This does not independently confirm bank settlement."
        )

    result["trusted_payment_status"] = trusted_status
    result["image_security_disclaimer"] = image_security.get("disclaimer")
    payment_risk = _compute_payment_verification_risk(
        result["verification_status"], mismatches
    )
    ml_assessment = _predict_screenshot_ml(
        image_path, ocr_result, fields, missing_fields, record, mismatches, image_security
    )
    result["ml_assessment"] = ml_assessment
    combined_score = max(
        payment_risk["risk_score"],
        float(image_security["risk_score"]),
    )
    if ml_assessment.get("model_loaded"):
        combined_score = round(
            0.70 * combined_score + 0.30 * float(ml_assessment["ml_score"]), 2
        )
        # Keep deterministic confirmed mismatches/failures in HIGH/CRITICAL range.
        if result["verification_status"] in {"MISMATCH", "FAILED", "DUPLICATE_REFERENCE"}:
            combined_score = max(combined_score, 65.0)
        elif result["verification_status"] == "MATCHED_TO_RECORD" and not image_security.get("flagged_for_review"):
            combined_score = min(combined_score, 25.0)
    result["payment_verification_risk"] = payment_risk
    result["risk_score"] = combined_score
    result["risk_level"] = _risk_level_from_score(combined_score)
    result["recommended_action"] = STATUS_ACTIONS[result["verification_status"]]
    if not result["reasons"]:
        result["reasons"] = [
            "Extracted fields match the trusted demo payment record."
        ]

    return result
