import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from services.database_service import get_payment_record_by_reference
from services.image_security_service import analyze_image_security
from services.ocr_service import extract_payment_data

TIMESTAMP_FORMATS = (
    "%I:%M %p on %d %b %Y",
    "%I:%M %p on %d %B %Y",
    "%d %b %Y, %I:%M %p",
    "%d %b %Y %I:%M %p",
    "%d %B %Y, %I:%M %p",
    "%d %b %Y at %I:%M %p",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%d/%m/%Y %I:%M %p",
    "%d/%m/%Y %H:%M",
    "%d-%m-%Y %I:%M %p",
    "%d-%m-%Y %H:%M",
    "%d %b %Y",
)


def _normalize_status(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    upper = value.strip().upper()
    if upper in {"SUCCESS", "SUCCESSFUL", "COMPLETED", "PAID"}:
        return "SUCCESS"
    if upper in {"PENDING", "PROCESSING", "IN_PROGRESS", "INITIATED"}:
        return "PENDING"
    if upper in {"FAILED", "DECLINED", "CANCELLED", "REJECTED"}:
        return "FAILED"
    return upper


def _parse_timestamp(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    cleaned = re.sub(r"\s+", " ", value.strip())
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


def _compare_transaction_id(
    extracted_tx: Optional[str],
    extracted_utr: Optional[str],
    trusted_record: Dict[str, Any],
) -> Dict[str, Any]:
    trusted_tx = str(trusted_record.get("transaction_id") or "").strip()
    trusted_utr = str(trusted_record.get("utr") or "").strip()

    matched = False
    if extracted_tx and trusted_tx and extracted_tx.strip().lower() == trusted_tx.lower():
        matched = True
    elif extracted_tx and trusted_utr and extracted_tx.strip().lower() == trusted_utr.lower():
        matched = True
    elif extracted_utr and trusted_utr and extracted_utr.strip().lower() == trusted_utr.lower():
        matched = True

    return {
        "extracted": extracted_tx or extracted_utr,
        "trusted": trusted_tx,
        "matched": matched,
    }


def _compare_amount(
    extracted_amount: Optional[float], trusted_amount: Any
) -> Dict[str, Any]:
    try:
        trusted_val = float(trusted_amount)
    except (TypeError, ValueError):
        trusted_val = None

    try:
        extracted_val = float(extracted_amount) if extracted_amount is not None else None
    except (TypeError, ValueError):
        extracted_val = None

    matched = (
        extracted_val is not None
        and trusted_val is not None
        and abs(extracted_val - trusted_val) <= 0.01
    )
    return {
        "extracted": extracted_val,
        "trusted": trusted_val,
        "matched": matched,
    }


def _compare_upi(
    extracted_upi: Optional[str], trusted_upi: Optional[str]
) -> Dict[str, Any]:
    ext = extracted_upi.strip() if extracted_upi else None
    tru = trusted_upi.strip() if trusted_upi else None

    if not ext or not tru:
        return {"extracted": ext, "trusted": tru, "matched": False}

    if ext.lower() == tru.lower():
        return {"extracted": ext, "trusted": tru, "matched": True}

    # Support masked UPI handles like XXXXXX0446@naviaxis vs 9876540446@naviaxis
    if "@" in ext and "@" in tru:
        ext_handle, ext_domain = ext.lower().split("@", 1)
        tru_handle, tru_domain = tru.lower().split("@", 1)
        if ext_domain == tru_domain:
            ext_visible = re.sub(r"^[x•*]+", "", ext_handle)
            tru_visible = re.sub(r"^[x•*]+", "", tru_handle)
            if (
                len(ext_visible) >= 4
                and tru_visible.endswith(ext_visible)
            ) or (
                len(tru_visible) >= 4
                and ext_visible.endswith(tru_visible)
            ):
                return {"extracted": ext, "trusted": tru, "matched": True}

    return {"extracted": ext, "trusted": tru, "matched": False}


def _compare_timestamp(
    extracted_ts: Optional[str], trusted_ts: Optional[str]
) -> Dict[str, Any]:
    ext = extracted_ts.strip() if extracted_ts else None
    tru = trusted_ts.strip() if trusted_ts else None

    if not ext or not tru:
        return {"extracted": ext, "trusted": tru, "matched": False}

    if ext.lower() == tru.lower():
        return {"extracted": ext, "trusted": tru, "matched": True}

    dt_ext = _parse_timestamp(ext)
    dt_tru = _parse_timestamp(tru)
    if dt_ext and dt_tru:
        # Allow up to 2 minutes tolerance for UI display rounding
        diff_seconds = abs((dt_ext - dt_tru).total_seconds())
        return {
            "extracted": ext,
            "trusted": tru,
            "matched": diff_seconds <= 120,
        }

    return {"extracted": ext, "trusted": tru, "matched": False}


def _compare_status(
    extracted_status: Optional[str], trusted_status: Optional[str]
) -> Tuple[Dict[str, Any], Optional[str], Optional[str]]:
    ext_norm = _normalize_status(extracted_status)
    tru_norm = _normalize_status(trusted_status)
    matched = ext_norm is not None and tru_norm is not None and ext_norm == tru_norm
    return (
        {
            "extracted": ext_norm,
            "trusted": tru_norm,
            "matched": matched,
        },
        ext_norm,
        tru_norm,
    )


def verify_payment_against_db(
    extracted_fields: Dict[str, Any],
    security_result: Optional[Dict[str, Any]] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Verify extracted payment fields against trusted SQLite payment records and image security findings.

    Outcomes:
    - VERIFIED: All required details match a trusted successful transaction and no tampering flags raised.
    - FLAGGED_FOR_REVIEW: Database details match (or transaction is pending), but image security detected suspicious manipulation.
    - PENDING: Trusted transaction exists and core details match, but trusted status is PENDING.
    - NOT_FOUND: No matching transaction exists in the trusted database.
    - MISMATCH: Trusted transaction exists, but one or more required payment details disagree.
    """
    tx_id = extracted_fields.get("transaction_id")
    utr = extracted_fields.get("utr")

    trusted_record = get_payment_record_by_reference(
        transaction_id=tx_id,
        utr=utr,
        db_path=db_path,
    )

    flagged_for_review = bool(
        security_result and security_result.get("flagged_for_review")
    )

    if not trusted_record:
        return {
            "verification_status": "NOT_FOUND",
            "database_outcome": "NOT_FOUND",
            "flagged_for_review": flagged_for_review,
            "summary": (
                "No matching transaction was found in the trusted payment database."
            ),
            "mismatched_fields": [],
            "field_comparisons": {
                "transaction_id": {"extracted": tx_id or utr, "trusted": None, "matched": False},
                "amount": {"extracted": extracted_fields.get("amount"), "trusted": None, "matched": False},
                "receiver_upi_id": {"extracted": extracted_fields.get("receiver_upi_id"), "trusted": None, "matched": False},
                "timestamp": {"extracted": extracted_fields.get("timestamp"), "trusted": None, "matched": False},
                "payment_status": {"extracted": _normalize_status(extracted_fields.get("payment_status")), "trusted": None, "matched": False},
            },
            "trusted_record": None,
        }

    tx_cmp = _compare_transaction_id(tx_id, utr, trusted_record)
    amt_cmp = _compare_amount(extracted_fields.get("amount"), trusted_record.get("amount"))
    upi_cmp = _compare_upi(extracted_fields.get("receiver_upi_id"), trusted_record.get("receiver_upi_id"))
    ts_cmp = _compare_timestamp(extracted_fields.get("timestamp"), trusted_record.get("timestamp"))
    status_cmp, ext_status, tru_status = _compare_status(
        extracted_fields.get("payment_status"), trusted_record.get("payment_status")
    )

    field_comparisons = {
        "transaction_id": tx_cmp,
        "amount": amt_cmp,
        "receiver_upi_id": upi_cmp,
        "timestamp": ts_cmp,
        "payment_status": status_cmp,
    }

    core_mismatches: List[str] = [
        name
        for name in ("transaction_id", "amount", "receiver_upi_id", "timestamp")
        if not field_comparisons[name]["matched"]
    ]

    all_mismatches = list(core_mismatches)
    if not status_cmp["matched"]:
        all_mismatches.append("payment_status")

    # Determine raw database outcome
    if core_mismatches:
        db_outcome = "MISMATCH"
        summary = (
            "Trusted transaction found, but one or more required payment details disagree: "
            + ", ".join(core_mismatches)
            + "."
        )
    elif tru_status == "PENDING":
        if ext_status == "FAILED":
            db_outcome = "MISMATCH"
            summary = "Screenshot reports FAILED while the trusted transaction is PENDING."
        else:
            db_outcome = "PENDING"
            summary = "Trusted transaction exists in the database with status PENDING."
    elif tru_status == "SUCCESS":
        if status_cmp["matched"]:
            db_outcome = "VERIFIED"
            summary = "All required payment details match a trusted successful transaction."
        else:
            db_outcome = "MISMATCH"
            summary = (
                "Trusted transaction is SUCCESS, but screenshot payment status disagrees "
                f"(extracted={ext_status})."
            )
    else:
        db_outcome = "MISMATCH"
        summary = f"Trusted transaction status is {tru_status}, not SUCCESS."

    # Apply forensic manipulation review gate
    final_status = db_outcome
    if flagged_for_review and db_outcome in {"VERIFIED", "PENDING"}:
        final_status = "FLAGGED_FOR_REVIEW"
        summary = (
            f"Database check returned {db_outcome}, but suspicious image manipulation "
            "indicators were detected; evidence has been flagged for manual review "
            "instead of automatic verification."
        )

    return {
        "verification_status": final_status,
        "database_outcome": db_outcome,
        "flagged_for_review": flagged_for_review,
        "summary": summary,
        "mismatched_fields": all_mismatches,
        "field_comparisons": field_comparisons,
        "trusted_record": trusted_record,
    }


def verify_payment_screenshot(
    image_path: str,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Execute the complete verification workflow for a saved payment screenshot:
    1. Image manipulation & security analysis
    2. OCR extraction & parsing
    3. Trusted SQLite database lookup & payment verification
    """
    security_result = analyze_image_security(image_path)
    ocr_result = extract_payment_data(image_path)
    verification_result = verify_payment_against_db(
        extracted_fields=ocr_result.get("extracted_fields", {}),
        security_result=security_result,
        db_path=db_path,
    )

    return {
        "verification_status": verification_result["verification_status"],
        "database_outcome": verification_result["database_outcome"],
        "flagged_for_review": verification_result["flagged_for_review"],
        "summary": verification_result["summary"],
        "field_comparisons": verification_result["field_comparisons"],
        "mismatched_fields": verification_result["mismatched_fields"],
        "extracted_payment_details": ocr_result.get("extracted_fields", {}),
        "ocr_missing_fields": ocr_result.get("missing_fields", []),
        "ocr_warnings": ocr_result.get("warnings", []),
        "image_security": security_result,
        "trusted_record": verification_result["trusted_record"],
    }
