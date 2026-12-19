import re
from pathlib import Path
from typing import Any, Dict, List

import cv2
import numpy as np

# Known image editing / generation software signatures in EXIF/XMP/PNG metadata
EDITING_SOFTWARE_SIGNATURES = (
    "adobe photoshop",
    "photoshop",
    "gimp",
    "canva",
    "picsart",
    "snapseed",
    "photopea",
    "paint.net",
    "pixlr",
    "coreldraw",
    "affinity photo",
    "imagemagick",
    "pixellab",
    "lightroom",
)

FORENSIC_DISCLAIMER = (
    "Image forensic analysis detects compression, edge, noise, and metadata "
    "inconsistencies to estimate tampering risk; it does not by itself prove "
    "that a screenshot is fake or genuine."
)


def _detect_editing_software(raw_bytes: bytes) -> List[str]:
    """Scan image header/metadata bytes for known photo-editing tool signatures."""
    # Check the first 64 KB and trailing 32 KB where EXIF/XMP/iTXt chunks reside
    sample = raw_bytes[:65536] + raw_bytes[-32768:]
    decoded = sample.decode("latin-1", errors="ignore").lower()
    found: List[str] = []
    for sig in EDITING_SOFTWARE_SIGNATURES:
        if re.search(rf"\b{re.escape(sig)}\b", decoded):
            found.append(sig)
    return sorted(set(found))


def _compute_ela_metrics(image: np.ndarray) -> Dict[str, float]:
    """
    Compute Error Level Analysis (ELA) metrics at JPEG Q=95 and Q=90 across 64x64 tiles
    to identify localized compression or freshly overlaid text anomalies.
    """
    h, w = image.shape[:2]
    tile = 64
    ratios: Dict[int, float] = {}
    max_means: Dict[int, float] = {}

    for quality in (95, 90):
        ok, encoded = cv2.imencode(
            ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        )
        if not ok:
            ratios[quality] = 0.0
            max_means[quality] = 0.0
            continue

        recompressed = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        diff = np.mean(cv2.absdiff(image, recompressed).astype(np.float32), axis=2)

        tile_means: List[float] = []
        for y in range(0, max(1, h - tile + 1), tile):
            for x in range(0, max(1, w - tile + 1), tile):
                tile_means.append(float(np.mean(diff[y : y + tile, x : x + tile])))

        if not tile_means:
            tile_means = [float(np.mean(diff))]

        arr = np.array(tile_means, dtype=np.float32)
        median_val = float(np.median(arr))
        max_val = float(np.max(arr))
        ratios[quality] = max_val / (median_val + 0.05)
        max_means[quality] = max_val

    return {
        "ela95_ratio": round(ratios[95], 2),
        "ela90_ratio": round(ratios[90], 2),
        "ela95_max_tile": round(max_means[95], 2),
        "ela90_max_tile": round(max_means[90], 2),
    }


def _detect_suspicious_box_seams(image: np.ndarray) -> int:
    """
    Detect localized axis-aligned rectangular patch corners inside the payment card area
    (common when an original amount/ID is covered with a painted box or pasted crop).
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    roi = gray[int(h * 0.12) : int(h * 0.65), int(w * 0.06) : int(w * 0.94)]
    if roi.size == 0:
        return 0

    edges = cv2.Canny(roi, 10, 30)
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (35, 1))
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 25))
    h_lines = cv2.morphologyEx(edges, cv2.MORPH_OPEN, h_kernel)
    v_lines = cv2.morphologyEx(edges, cv2.MORPH_OPEN, v_kernel)

    overlap = cv2.bitwise_and(
        cv2.dilate(h_lines, np.ones((5, 5), np.uint8)),
        cv2.dilate(v_lines, np.ones((5, 5), np.uint8)),
    )
    num_labels, _ = cv2.connectedComponents(overlap)
    return max(0, int(num_labels) - 1)


def _compute_noise_inconsistency(image: np.ndarray) -> float:
    """
    Measure local high-frequency noise variation across 48x48 blocks in the payment details region.
    Spliced or airbrushed edits often alter the local noise floor relative to surrounding blocks.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    roi = gray[int(h * 0.12) : int(h * 0.62), int(w * 0.06) : int(w * 0.94)]
    if roi.shape[0] < 48 or roi.shape[1] < 48:
        return 0.0

    residual = np.abs(
        roi.astype(np.float32) - cv2.medianBlur(roi, 5).astype(np.float32)
    )
    rh, rw = roi.shape
    block_stds: List[float] = []
    for y in range(0, rh - 48 + 1, 48):
        for x in range(0, rw - 48 + 1, 48):
            block_stds.append(float(np.std(residual[y : y + 48, x : x + 48])))

    if not block_stds:
        return 0.0

    arr = np.array(block_stds, dtype=np.float32)
    non_zero = arr[arr > 0.5]
    if non_zero.size < 2:
        return 0.0
    median_std = float(np.percentile(non_zero, 50))
    return round(float(np.max(arr)) / (median_std + 2.0), 2)


def analyze_image_security(image_path: str) -> Dict[str, Any]:
    """
    Run OpenCV-based forensic and metadata security checks on a payment screenshot.
    Returns risk score (0-100), risk level, review flag, detected indicators, and disclaimer.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found for security check: {path}")

    raw_bytes = path.read_bytes()
    image = cv2.imdecode(np.frombuffer(raw_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Unable to decode image for security analysis.")

    height, width = image.shape[:2]
    indicators: List[Dict[str, Any]] = []
    risk_score = 0.0

    # 1. Editing software metadata signature check
    software_hits = _detect_editing_software(raw_bytes)
    if software_hits:
        risk_score += 45.0
        indicators.append(
            {
                "indicator": "EDITING_SOFTWARE_METADATA",
                "severity": "HIGH",
                "detail": f"Detected image-editing software signature(s) in metadata: {', '.join(software_hits)}.",
                "metric": software_hits,
            }
        )

    # 2. Error Level Analysis (ELA) spatial anomaly check
    ela = _compute_ela_metrics(image)
    if ela["ela95_ratio"] >= 20.0 and ela["ela95_max_tile"] >= 6.0:
        risk_score += 30.0
        indicators.append(
            {
                "indicator": "LOCALIZED_ELA_SPIKE",
                "severity": "MEDIUM",
                "detail": "Localized compression error spike detected relative to median image regions.",
                "metric": ela["ela95_ratio"],
            }
        )
    elif ela["ela95_ratio"] >= 18.0 and ela["ela95_max_tile"] >= 4.5:
        risk_score += 15.0
        indicators.append(
            {
                "indicator": "MODERATE_ELA_VARIANCE",
                "severity": "LOW",
                "detail": "Moderate localized compression difference detected across regions.",
                "metric": ela["ela95_ratio"],
            }
        )

    # 3. Rectangular patch / seam corner check in payment card region
    box_corners = _detect_suspicious_box_seams(image)
    if box_corners >= 4:
        risk_score += 30.0
        indicators.append(
            {
                "indicator": "RECTANGULAR_PATCH_SEAMS",
                "severity": "MEDIUM",
                "detail": "Detected rectangular edge corners inside the payment details region consistent with a possible overlay or pasted patch.",
                "metric": box_corners,
            }
        )

    # 4. High-frequency noise floor inconsistency
    noise_ratio = _compute_noise_inconsistency(image)
    if noise_ratio >= 6.5:
        risk_score += 20.0
        indicators.append(
            {
                "indicator": "NOISE_FLOOR_INCONSISTENCY",
                "severity": "MEDIUM",
                "detail": "Significant variation in local high-frequency noise across payment detail blocks.",
                "metric": noise_ratio,
            }
        )

    # 5. Resolution / aspect ratio sanity check (clipped or abnormally tiny receipt)
    aspect_ratio = round(height / max(width, 1), 2)
    if width < 320 or height < 400:
        risk_score += 15.0
        indicators.append(
            {
                "indicator": "LOW_RESOLUTION_SCREENSHOT",
                "severity": "LOW",
                "detail": f"Screenshot resolution ({width}x{height}) is unusually small for a mobile payment receipt.",
                "metric": f"{width}x{height}",
            }
        )

    risk_score = min(100.0, round(risk_score, 2))
    if risk_score >= 60.0:
        risk_level = "HIGH"
    elif risk_score >= 40.0:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    flagged_for_review = risk_score >= 40.0

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "flagged_for_review": flagged_for_review,
        "indicators": indicators,
        "metrics": {
            **ela,
            "suspicious_box_corners": box_corners,
            "noise_ratio": noise_ratio,
            "resolution": f"{width}x{height}",
            "aspect_ratio": aspect_ratio,
            "editing_software_detected": software_hits,
        },
        "disclaimer": FORENSIC_DISCLAIMER,
    }
