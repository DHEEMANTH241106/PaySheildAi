import logging

# Module constants
RISK_THRESHOLD_LOW = 29
RISK_THRESHOLD_MEDIUM = 59

# Initialize logger
from backend.services.transaction.logger import get_module_logger
logger = get_module_logger("transaction_module")
