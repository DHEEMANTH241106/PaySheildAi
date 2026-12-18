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
    order,
    image_path: Path,
):
    ocr_result = extract_payment_data(str(image_path))

    if not ocr_result or not ocr_result.get("success"):
        return {
            "verification_status": "INCOMPLETE",
            "message": "Could not extract payment details from the screenshot.",
            "ocr_error": ocr_result.get("error") if ocr_result else "OCR failed",
        }

    fields = ocr_result.get("extracted_fields", {})
    raw_text = ocr_result.get("raw_text", "")
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # Extract the actual transaction ID. Do not substitute UTR.
    transaction_id = _extract_transaction_id(lines, raw_text)

    amount = _parse_amount(fields.get("amount"))
    receiver_upi = fields.get("receiver_upi_id")
    timestamp = _parse_timestamp(fields.get("timestamp"))
    screenshot_status = str(
        fields.get("payment_status") or ""
    ).strip().upper()

    result = {
        "verification_status": "INCOMPLETE",
        "transaction_reference": transaction_id,
        "matched_fields": [],
        "mismatched_fields": [],
        "ocr_missing_fields": ocr_result.get("missing_fields", []),
        "ocr_warnings": ocr_result.get("warnings", []),
    }

    if not transaction_id or amount is None or not receiver_upi or not timestamp or not screenshot_status:
        result["message"] = "Required payment details are missing or unreadable."
        return result

    record = db.query(PaymentRecord).filter_by(
        merchant_id=merchant_id,
        order_id=order.order_id,
        transaction_reference=transaction_id,
    ).first()

    if record is None:
        result["verification_status"] = "NOT_FOUND"
        result["message"] = "No matching trusted payment record was found."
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

    image_security = analyze_image_security(str(image_path))
    result["image_security"] = image_security

    if image_security.get("flagged_for_review"):
        result["verification_status"] = "FLAGGED_FOR_REVIEW"
        result["message"] = "Image security checks flagged this screenshot for manual review."

    elif mismatches:
        result["verification_status"] = "MISMATCH"
        result["message"] = "One or more screenshot details do not match the trusted payment record."

    elif trusted_status == "PENDING":
        result["verification_status"] = "PENDING"
        result["message"] = "The matching trusted payment record is still pending."

    elif trusted_status != "SUCCESS":
        result["verification_status"] = "MISMATCH"
        result["message"] = "The trusted payment record is not successful."

    else:
        result["verification_status"] = "MATCHED_TO_RECORD"
        result["message"] = (
            "Screenshot details match the server-side payment record. "
            "This does not independently confirm bank settlement."
        )

    result["trusted_payment_status"] = trusted_status
    result["image_security_disclaimer"] = image_security.get("disclaimer")

    return result
