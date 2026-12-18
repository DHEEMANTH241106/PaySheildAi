import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

import cv2 
import numpy as np
from fastapi import UploadFile

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_ROOT = BASE_DIR / "uploads"
TEMP_UPLOAD_DIR = UPLOAD_ROOT / "temp"
EVIDENCE_UPLOAD_DIR = UPLOAD_ROOT / "evidence"

DEFAULT_TEMP_RETENTION_HOURS = 24
DEFAULT_EVIDENCE_RETENTION_DAYS = 30


def ensure_upload_dirs() -> None:
    """Create managed upload directories if they do not exist."""
    TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    EVIDENCE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _sanitize_extension(raw_filename: Optional[str]) -> str:
    """
    Safely extract and validate file extension while guarding against path traversal
    and null-byte injection in user-supplied filenames.
    """
    if not raw_filename or "\x00" in raw_filename:
        raise ValueError("Invalid filename.")

    # Reject explicit directory traversal attempts in the provided filename
    if ".." in Path(raw_filename).parts:
        raise ValueError("Unsafe filename detected.")

    safe_name = Path(raw_filename).name
    extension = Path(safe_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only JPG, JPEG and PNG files are allowed.")

    return extension


def _validate_image_bytes(contents: bytes, extension: str) -> None:
    """Verify file size, magic bytes, and OpenCV image decoding."""
    if not contents:
        raise ValueError("Uploaded file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise ValueError("File size must not exceed 5 MB.")

    if extension == ".png":
        valid_signature = contents.startswith(b"\x89PNG\r\n\x1a\n")
    else:
        valid_signature = contents.startswith(b"\xff\xd8\xff")

    if not valid_signature:
        raise ValueError("File content does not match its extension.")

    image_array = np.frombuffer(contents, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Invalid or corrupted image.")

    height, width = image.shape[:2]
    if width < 16 or height < 16:
        raise ValueError("Image dimensions are too small.")
    if width * height > MAX_IMAGE_PIXELS:
        raise ValueError("Image dimensions are too large.")


def _safe_resolve_within(target: Path, parent_dir: Path) -> Path:
    """Ensure target path strictly resides inside parent_dir."""
    resolved_parent = parent_dir.resolve()
    resolved_target = target.resolve()
    if resolved_target.parent != resolved_parent:
        raise ValueError("Resolved upload path escapes the target directory.")
    return resolved_target


async def validate_and_save_upload(
    file: UploadFile,
    target_dir: Optional[Path] = None,
) -> Path:
    """
    Validate an uploaded payment screenshot and save it securely with a unique filename.
    """
    ensure_upload_dirs()
    destination_dir = (target_dir or TEMP_UPLOAD_DIR).resolve()
    destination_dir.mkdir(parents=True, exist_ok=True)

    extension = _sanitize_extension(file.filename)

    contents = await file.read(MAX_FILE_SIZE + 1)
    _validate_image_bytes(contents, extension)

    unique_name = f"payshield_{uuid.uuid4().hex}{extension}"
    destination_path = _safe_resolve_within(destination_dir / unique_name, destination_dir)

    destination_path.write_bytes(contents)
    return destination_path


def retain_evidence(
    source_path: Path,
    case_label: Optional[str] = None,
) -> Path:
    """
    Move a validated screenshot from temporary storage into the evidence retention directory.
    """
    ensure_upload_dirs()
    resolved_src = source_path.resolve()
    if not resolved_src.exists():
        raise FileNotFoundError(f"Source upload not found: {source_path}")

    extension = resolved_src.suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Invalid evidence file extension.")

    safe_prefix = "evidence"
    if case_label:
        cleaned = re.sub(r"[^A-Za-z0-9_-]", "", case_label)[:32]
        if cleaned:
            safe_prefix = f"evidence_{cleaned}"

    evidence_name = f"{safe_prefix}_{uuid.uuid4().hex[:12]}{extension}"
    evidence_path = _safe_resolve_within(
        EVIDENCE_UPLOAD_DIR / evidence_name, EVIDENCE_UPLOAD_DIR
    )

    shutil.move(str(resolved_src), str(evidence_path))
    return evidence_path


def cleanup_temp_file(file_path: Optional[Path]) -> bool:
    """
    Safely delete a temporary file only if it resides inside TEMP_UPLOAD_DIR.
    """
    if not file_path:
        return False
    try:
        resolved = file_path.resolve()
        if resolved.parent == TEMP_UPLOAD_DIR.resolve() and resolved.is_file():
            resolved.unlink()
            return True
    except OSError:
        return False
    return False


def cleanup_expired_files(
    max_temp_age_hours: int = DEFAULT_TEMP_RETENTION_HOURS,
    max_evidence_age_days: int = DEFAULT_EVIDENCE_RETENTION_DAYS,
) -> dict:
    """
    Remove expired temporary uploads and expired retained evidence beyond retention thresholds.
    """
    ensure_upload_dirs()
    now = time.time()
    temp_cutoff = now - (max_temp_age_hours * 3600)
    evidence_cutoff = now - (max_evidence_age_days * 86400)

    removed_temp = 0
    for item in TEMP_UPLOAD_DIR.iterdir():
        if item.is_file() and item.stat().st_mtime < temp_cutoff:
            item.unlink(missing_ok=True)
            removed_temp += 1

    removed_evidence = 0
    for item in EVIDENCE_UPLOAD_DIR.iterdir():
        if item.is_file() and item.stat().st_mtime < evidence_cutoff:
            item.unlink(missing_ok=True)
            removed_evidence += 1

    return {
        "removed_temp_files": removed_temp,
        "removed_evidence_files": removed_evidence,
    }
