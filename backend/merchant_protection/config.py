"""Small environment-backed settings module."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _integer(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PACKAGE_DIR.parent
DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{(PROJECT_DIR / 'merchant_protection.db').as_posix()}"
)
DEMO_MODE = os.getenv("DEMO_MODE", "true").strip().lower() in {"1", "true", "yes"}
UPI_QR_MODE = os.getenv("UPI_QR_MODE", "demo").strip().lower()
ORDER_EXPIRY_MINUTES = max(1, _integer("ORDER_EXPIRY_MINUTES", 60))
HTTP_TIMEOUT_SECONDS = max(1, _integer("HTTP_TIMEOUT_SECONDS", 3))
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000"
    ).split(",")
    if origin.strip()
]
VERIFICATION_SERVICE_URL = os.getenv("VERIFICATION_SERVICE_URL", "").rstrip("/")
RISK_SERVICE_URL = os.getenv("RISK_SERVICE_URL", "").rstrip("/")
FRAUD_INTELLIGENCE_URL = os.getenv("FRAUD_INTELLIGENCE_URL", "").rstrip("/")
