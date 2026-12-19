from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from merchant_protection.models import PaymentRecord
from merchant_protection.services.guna_ocr_service import (
    extract_payment_data,
    _extract_transaction_id,
)
from merchant_protection.services.guna_image_security_service import (
    analyze_image_security,
)

STATUS_ACTIONS = {
    "INCOMPLETE": "UPLOAD_A_CLEARER_SCREENSHOT",
    "NOT_FOUND": "CHECK_THE_PAYMENT_WITH_YOUR_PROVIDER",
    "FLAGGED_FOR_REVIEW": "REVIEW_MANUALLY_AND_CHECK_THE_TRUSTED_RECORD",
    "MISMATCH": "DO_NOT_ACCEPT_AS_PAID_UNTIL_VERIFIED",
    "PENDING": "CHECK_THE_TRUSTED_PAYMENT_STATUS",
    "MATCHED_TO_RECORD": "MATCHED_TO_DEMO_RECORD_NOT_BANK_SETTLEMENT",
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
        "risk_score": image_security["risk_score"],
        "risk_level": image_security["risk_level"],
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
        return result

    if not transaction_id or amount is None or not receiver_upi or not timestamp or not screenshot_status:
        result["message"] = "Required payment details are missing or unreadable."
        result["reasons"] = [
            "One or more required payment fields could not be extracted."
        ]
        return result

    record_query = db.query(PaymentRecord).filter(
        PaymentRecord.merchant_id == merchant_id,
        PaymentRecord.transaction_reference == transaction_id,
    )
    if order is not None:
        record_query = record_query.filter(PaymentRecord.order_id == order.order_id)
    record = record_query.first()

    if record is None:
        result["verification_status"] = "NOT_FOUND"
        result["message"] = "No matching trusted payment record was found."
        result["reasons"] = [
            "No trusted demo payment record matches this order and transaction reference."
        ]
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

    if image_security.get("flagged_for_review"):
        result["verification_status"] = "FLAGGED_FOR_REVIEW"
        result["message"] = "Image security checks flagged this screenshot for manual review."
        result["risk_score"] = max(image_security["risk_score"], 75)
        result["risk_level"] = "HIGH"

    elif mismatches:
        result["verification_status"] = "MISMATCH"
        result["message"] = "One or more screenshot details do not match the trusted payment record."
        result["risk_score"] = max(image_security["risk_score"], 80)
        result["risk_level"] = "HIGH"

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
        result["risk_score"] = image_security["risk_score"]
        result["risk_level"] = image_security["risk_level"]
    result["recommended_action"] = STATUS_ACTIONS[result["verification_status"]]
    if not result["reasons"]:
        result["reasons"] = [
            "Extracted fields match the trusted demo payment record."
        ]

    return result
