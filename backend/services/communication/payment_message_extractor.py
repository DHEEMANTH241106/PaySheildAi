"""Reusable payment-received message extraction helper (separate from fraud scoring)."""
import re
from typing import Any, Dict, Optional

from services.communication.upi_extractor import UPIExtractor

_upi_extractor = UPIExtractor()

_FAILED_RE = re.compile(r"\b(?:failed|declined|cancelled|rejected|reversed|unsuccessful)\b", re.IGNORECASE)
_PENDING_RE = re.compile(r"\b(?:pending|processing|initiated|awaiting)\b", re.IGNORECASE)
_OUTGOING_RE = re.compile(r"\b(?:debited|sent\s+to|paid\s+to|transferred\s+to)\b", re.IGNORECASE)
_RECEIVED_RE = re.compile(r"\b(?:received|credited|paid\s+you|sent\s+you|deposited)\b", re.IGNORECASE)
_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
    re.IGNORECASE,
)
_REF_RE = re.compile(
    r"(?:utr|upi\s*ref(?:\.|erence)?\s*(?:no\.?|id)?|ref(?:\.|erence)?\s*(?:no\.?|id)?|txn\s*id|transaction\s*id)\s*[:\-#]?\s*([A-Za-z0-9]{8,35})",
    re.IGNORECASE,
)
_FALLBACK_12_DIGIT_RE = re.compile(r"\b([0-9]{12})\b")


def extract_payment_confirmation_message(text: str) -> Dict[str, Any]:
    """
    Parse a notification or SMS/WhatsApp message to determine whether it
    represents a payment-received event and extract amount, reference, and UPI IDs.
    """
    cleaned = (text or "").strip()
    if not cleaned:
        return {
            "is_payment_received": False,
            "reason": "Empty message.",
            "amount_paise": None,
            "reference": None,
            "upi_ids": [],
        }

    if _FAILED_RE.search(cleaned):
        return {
            "is_payment_received": False,
            "reason": "Notification indicates a failed or declined payment, not a received payment.",
            "amount_paise": None,
            "reference": None,
            "upi_ids": _upi_extractor.extract_upi_ids(cleaned),
        }

    if _PENDING_RE.search(cleaned):
        return {
            "is_payment_received": False,
            "reason": "Notification indicates a pending payment, not a completed receipt.",
            "amount_paise": None,
            "reference": None,
            "upi_ids": _upi_extractor.extract_upi_ids(cleaned),
        }

    has_received = bool(_RECEIVED_RE.search(cleaned))
    has_outgoing = bool(_OUTGOING_RE.search(cleaned))
    if has_outgoing and not has_received:
        return {
            "is_payment_received": False,
            "reason": "Notification appears to be an outgoing debit rather than money received.",
            "amount_paise": None,
            "reference": None,
            "upi_ids": _upi_extractor.extract_upi_ids(cleaned),
        }

    if not has_received:
        return {
            "is_payment_received": False,
            "reason": "Could not confirm a received/credited payment from this notification text.",
            "amount_paise": None,
            "reference": None,
            "upi_ids": _upi_extractor.extract_upi_ids(cleaned),
        }

    amt_match = _AMOUNT_RE.search(cleaned)
    amount_paise: Optional[int] = None
    if amt_match:
        amount_paise = int(round(float(amt_match.group(1).replace(",", "")) * 100))

    ref_match = _REF_RE.search(cleaned) or _FALLBACK_12_DIGIT_RE.search(cleaned)
    reference = ref_match.group(1) if ref_match else None
    upi_ids = _upi_extractor.extract_upi_ids(cleaned)

    return {
        "is_payment_received": True,
        "reason": "Payment-received wording detected.",
        "amount_paise": amount_paise,
        "reference": reference,
        "upi_ids": upi_ids,
    }
