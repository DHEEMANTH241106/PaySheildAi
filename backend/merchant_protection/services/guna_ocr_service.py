import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import pytesseract


def _configure_tesseract() -> None:
    """Configure Tesseract executable path across Windows and Unix environments."""
    env_cmd = os.getenv("TESSERACT_CMD")
    if env_cmd and Path(env_cmd).exists():
        pytesseract.pytesseract.tesseract_cmd = env_cmd
        return

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        pytesseract.pytesseract.tesseract_cmd = which_cmd
        return

    default_windows_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if default_windows_path.exists():
        pytesseract.pytesseract.tesseract_cmd = str(default_windows_path)


_configure_tesseract()


def preprocess_image_for_ocr(image: np.ndarray, use_threshold: bool = False) -> np.ndarray:
    """
    Preprocess a payment screenshot for optimal OCR accuracy.
    - Converts BGR image to grayscale
    - Inverts dark-mode screenshots so text is dark on a light background
    - Upscales small images while preserving crisp native resolution on HD screenshots
    - Optionally applies Otsu binarization as a fallback pass
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # Invert dark-mode UIs (white/light text on dark background)
    if float(np.mean(gray)) < 127.0:
        gray = cv2.bitwise_not(gray)

    height, width = gray.shape[:2]
    if width < 500:
        scale = max(1.5, 800.0 / max(width, 1))
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    if use_threshold:
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        _, processed = cv2.threshold(
            blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        return processed

    return gray


def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from a payment screenshot using OpenCV preprocessing and Tesseract OCR.
    Includes Otsu and adaptive-threshold fallbacks for camera-captured or unevenly lit images.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Screenshot not found: {path}")

    image = cv2.imread(str(path))
    if image is None:
        raise ValueError("Unable to read or decode the screenshot image.")

    primary_img = preprocess_image_for_ocr(image, use_threshold=False)
    extracted_text = pytesseract.image_to_string(
        primary_img, config="--oem 3 --psm 6"
    ).strip()

    # Fallback 1: Otsu thresholded pass if primary pass produced sparse text
    if len(extracted_text) < 25:
        fallback_img = preprocess_image_for_ocr(image, use_threshold=True)
        fallback_text = pytesseract.image_to_string(
            fallback_img, config="--oem 3 --psm 6"
        ).strip()
        if len(fallback_text) > len(extracted_text):
            extracted_text = fallback_text

    # Fallback 2: CLAHE + adaptive threshold for camera photos of screens (glare / uneven lighting)
    has_core_markers = bool(
        re.search(r"@", extracted_text)
        and re.search(r"(?:₹|rs\.?|inr)\s*[0-9]", extracted_text, re.IGNORECASE)
    )
    if not has_core_markers or len(extracted_text) < 40:
        gray = preprocess_image_for_ocr(image, use_threshold=False)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        adaptive = cv2.adaptiveThreshold(
            enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
        )
        adaptive_text = pytesseract.image_to_string(
            adaptive, config="--oem 3 --psm 6"
        ).strip()
        adaptive_has_markers = bool(
            re.search(r"@", adaptive_text)
            and re.search(r"(?:₹|rs\.?|inr)\s*[0-9]", adaptive_text, re.IGNORECASE)
        )
        if adaptive_has_markers and (not has_core_markers or len(adaptive_text) > len(extracted_text)):
            extracted_text = adaptive_text

    return extracted_text


def _extract_amount(lines: List[str], full_text: str) -> Optional[float]:
    """
    Extract payment amount from OCR lines.
    Prioritizes explicit currency symbols and the 'Paid to' / 'Amount' section,
    avoiding common footer text like 'up to 10,000'.
    """
    # 1. Explicit currency marker (₹, Rs, INR) outside promotional footer lines
    for line in lines:
        lower = line.lower()
        if "up to" in lower or "limit" in lower:
            continue
        match = re.search(
            r"(?:₹|rs\.?|inr)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
            line,
            re.IGNORECASE,
        )
        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                pass

    # 2. Look near 'Paid to' / 'Paid' / 'Amount' block (PhonePe often drops or garbles 'â‚¹' as '~' or leading digit on small text)
    for idx, line in enumerate(lines):
        if re.search(r"\bpaid\s+to\b|\bamount\b|\btotal\b", line, re.IGNORECASE):
            window = lines[idx : min(idx + 4, len(lines))]
            for candidate_line in window:
                if "@" in candidate_line:
                    continue
                # Match trailing or standalone amount like 'TEJA SAI 50', 'GUNDU NAGA ~30', '500.00'
                match = re.search(
                    r"(?:^|\s)[~₹]?\s*([0-9]{1,6}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)\s*$",
                    candidate_line,
                )
                if match:
                    try:
                        val = float(match.group(1).replace(",", ""))
                        if val > 0:
                            return val
                    except ValueError:
                        pass

    # 3. Fallback: 'Debited from' line (Note: Tesseract sometimes misreads 'â‚¹50' as '250' here, so only use if no other amount found)
    for idx, line in enumerate(lines):
        if re.search(r"\bdebited\s+from\b", line, re.IGNORECASE):
            window = lines[idx + 1 : min(idx + 3, len(lines))]
            for candidate_line in window:
                match = re.search(
                    r"(?:₹|rs\.?|inr)\s*([0-9]+(?:\.[0-9]{1,2})?)",
                    candidate_line,
                    re.IGNORECASE,
                )
                if match:
                    try:
                        return float(match.group(1))
                    except ValueError:
                        pass

    return None


def _extract_receiver_upi(lines: List[str], full_text: str) -> Optional[str]:
    """Extract receiver UPI ID (e.g., user@ybl, 123456@cnrb, XXXXXX0446@naviaxis)."""
    upi_pattern = re.compile(r"\b([A-Za-z0-9][A-Za-z0-9.\-_]{1,}@[A-Za-z]{2,20})\b")
    candidates: List[str] = []

    for line in lines:
        for match in upi_pattern.finditer(line):
            upi = match.group(1)
            # Filter out email domains or OCR-garbled bullet prefixes like 'eeeeee0446@...'
            handle, provider = upi.split("@", 1)
            if provider.lower() in {"gmail.com", "yahoo.com", "outlook.com"}:
                continue
            candidates.append(upi)

    if not candidates:
        return None

    # Prefer unmasked / clean 'XXXXXX...' over OCR-garbled bullet runs like 'eeeeee...'
    def _score(upi: str) -> int:
        handle = upi.split("@", 1)[0]
        score = 0
        if not re.match(r"^[eE•*]{4,}", handle):
            score += 10
        if "xxxxxx" in handle.lower():
            score += 5
        return score

    candidates.sort(key=_score, reverse=True)
    return candidates[0]


def _extract_transaction_id(lines: List[str], full_text: str) -> Optional[str]:
    """Extract payment app transaction ID (e.g., PhonePe T..., GPay CIC..., Paytm...)."""
    # 1. PhonePe-style Transaction ID starting with T + 15-30 digits
    phonepe_match = re.search(r"\b(T[0-9]{15,30})\b", full_text)
    if phonepe_match:
        return phonepe_match.group(1)

    # 2. Label-based lookup (Transaction ID / UPI Transaction ID / Reference ID)
    label_pattern = re.compile(
        r"(?:transaction\s*id|txn\s*id|upi\s*transaction\s*id|ref(?:erence)?\s*(?:id|no\.?))",
        re.IGNORECASE,
    )
    for idx, line in enumerate(lines):
        if label_pattern.search(line):
            same_line = re.search(r"[:\-#]?\s*([A-Za-z0-9]{10,35})\b", line[label_pattern.search(line).end():])
            if same_line:
                return same_line.group(1)
            if idx + 1 < len(lines):
                next_line_match = re.search(r"\b([A-Za-z0-9]{10,35})\b", lines[idx + 1])
                if next_line_match:
                    return next_line_match.group(1)

    return None


def _extract_utr(lines: List[str], full_text: str) -> Optional[str]:
    """Extract 12-digit / alphanumeric UTR or UPI Reference Number."""
    utr_match = re.search(
        r"\bUTR\b\s*[:\-#]?\s*([A-Za-z0-9]{10,25})", full_text, re.IGNORECASE
    )
    if utr_match:
        return utr_match.group(1)

    ref_match = re.search(
        r"\b(?:UPI\s*Ref(?:\.|erence)?\s*(?:No\.?|ID)?)\s*[:\-#]?\s*([0-9]{12})\b",
        full_text,
        re.IGNORECASE,
    )
    if ref_match:
        return ref_match.group(1)

    return None


def _extract_timestamp(lines: List[str], full_text: str) -> Optional[str]:
    """Extract payment date and timestamp string."""
    patterns = [
        # PhonePe: 12:38 PM on 21 Nov 2026
        r"\b([0-9]{1,2}:[0-9]{2}\s*(?:AM|PM)\s+on\s+[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})\b",
        # GPay / Paytm: 21 Nov 2026, 12:38 PM or 21 Nov 2026 at 12:38 PM
        r"\b([0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4}(?:\s*[,@]?\s*(?:at\s+)?[0-9]{1,2}:[0-9]{2}(?:\s*(?:AM|PM))?)?)\b",
        # Numeric ISO / slash dates: 2026-12-12 14:47(:00)? or 12/12/2026 02:47 PM
        r"\b([0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T\s][0-9]{2}:[0-9]{2}(?::[0-9]{2})?)?)\b",
        r"\b([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4}\s+[0-9]{1,2}:[0-9]{2}(?:\s*(?:AM|PM))?)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, full_text, re.IGNORECASE)
        if match:
            return re.sub(r"\s+", " ", match.group(1)).strip()
    return None


def _extract_payment_status(full_text: str) -> Optional[str]:
    """Normalize detected payment status to SUCCESS, PENDING, or FAILED."""
    lower = full_text.lower()
    if re.search(
        r"\b(?:transaction\s+successful|payment\s+successful|completed|paid\s+successfully|success)\b",
        lower,
    ):
        return "SUCCESS"
    if re.search(
        r"\b(?:pending|processing|in\s+progress|awaiting|initiated)\b",
        lower,
    ):
        return "PENDING"
    if re.search(
        r"\b(?:transaction\s+failed|payment\s+failed|failed|declined|cancelled|rejected)\b",
        lower,
    ):
        return "FAILED"
    return None


def _extract_sender(lines: List[str], full_text: str) -> Optional[str]:
    patterns = [
        r"\b(?:sender|paid\s+by|payer)\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9.\-_]{1,}@[A-Za-z]{2,20})",
        r"\b([A-Za-z0-9][A-Za-z0-9.\-_]{1,}@(?:ybl|okicici|okaxis|upi|paytm|ibl|axl))\b",
    ]
    receiver = _extract_receiver_upi(lines, full_text)
    for pattern in patterns:
        matches = re.findall(pattern, full_text, re.IGNORECASE)
        for value in matches:
            normalized = value.strip().lower()
            if normalized != (receiver or "").lower():
                return normalized
    return None


def parse_payment_details(raw_text: str) -> Dict[str, Any]:
    """
    Parse structured payment fields from raw OCR text.
    """
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    amount = _extract_amount(lines, raw_text)
    receiver_upi_id = _extract_receiver_upi(lines, raw_text)
    transaction_id = _extract_transaction_id(lines, raw_text)
    utr = _extract_utr(lines, raw_text)
    timestamp = _extract_timestamp(lines, raw_text)
    payment_status = _extract_payment_status(raw_text)
    sender_upi_id = _extract_sender(lines, raw_text)

    # Use UTR as transaction reference fallback if primary transaction_id is absent
    reference_id = transaction_id or utr

    extracted_fields = {
        "amount": amount,
        "receiver_upi_id": receiver_upi_id,
        "transaction_id": reference_id,
        "utr": utr,
        "timestamp": timestamp,
        "payment_status": payment_status,
        "sender_upi_id": sender_upi_id,
    }

    required_keys = ["amount", "receiver_upi_id", "transaction_id", "timestamp", "payment_status"]
    missing_fields = [k for k in required_keys if extracted_fields.get(k) is None]

    warnings: List[str] = []
    if not raw_text.strip():
        warnings.append("No readable text could be extracted from the image.")
    elif missing_fields:
        warnings.append(
            f"Missing or unreadable fields: {', '.join(missing_fields)}."
        )

    return {
        "success": len(raw_text.strip()) > 0,
        "raw_text": raw_text,
        "extracted_fields": extracted_fields,
        "missing_fields": missing_fields,
        "warnings": warnings,
    }


def extract_payment_data(image_path: str) -> Dict[str, Any]:
    """
    Full OCR pipeline: load & preprocess image, run Tesseract, and return structured JSON dict.
    Handles unreadable images and missing information cleanly.
    """
    try:
        raw_text = extract_text_from_image(image_path)
    except (FileNotFoundError, ValueError) as exc:
        return {
            "success": False,
            "error": str(exc),
            "raw_text": "",
            "extracted_fields": {
                "amount": None,
                "receiver_upi_id": None,
                "transaction_id": None,
                "utr": None,
                "timestamp": None,
                "payment_status": None,
            },
            "missing_fields": [
                "amount",
                "receiver_upi_id",
                "transaction_id",
                "timestamp",
                "payment_status",
            ],
            "warnings": [str(exc)],
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"OCR processing failed: {exc}",
            "raw_text": "",
            "extracted_fields": {
                "amount": None,
                "receiver_upi_id": None,
                "transaction_id": None,
                "utr": None,
                "timestamp": None,
                "payment_status": None,
            },
            "missing_fields": [
                "amount",
                "receiver_upi_id",
                "transaction_id",
                "timestamp",
                "payment_status",
            ],
            "warnings": [f"OCR engine error: {exc}"],
        }

    return parse_payment_details(raw_text)
