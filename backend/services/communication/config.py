from pathlib import Path

from services.transaction.logger import get_module_logger

# Risk score thresholds (provisional, aligned with transaction module)
RISK_THRESHOLD_LOW = 29
RISK_THRESHOLD_MEDIUM = 59

# Input validation limits
MAX_MESSAGE_LENGTH = 5000

# Model artifact paths
COMMUNICATION_DIR = Path(__file__).resolve().parent
BACKEND_DIR = COMMUNICATION_DIR.parents[1]
DEFAULT_MODEL_PATH = str(BACKEND_DIR / "ml" / "communication" / "artifacts" / "comm_classifier.pkl")
DEFAULT_VECTORIZER_PATH = str(BACKEND_DIR / "ml" / "communication" / "artifacts" / "tfidf_vectorizer.pkl")

# Module logger
logger = get_module_logger("communication_module")
