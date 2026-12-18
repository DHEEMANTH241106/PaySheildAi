from sqlalchemy.orm import Session

from services.fraud_intelligence import FraudIntelligenceService
from services.transaction.config import logger


class IntelligenceAdapter:
    def __init__(self):
        self.fraud_intelligence_service = FraudIntelligenceService()

    def get_fraud_intelligence(
        self,
        db: Session,
        receiver_upi_id: str
    ):
        return self.fraud_intelligence_service.get_fraud_intelligence(
            db, receiver_upi_id
        )

    def get_receiver_verification(
        self,
        receiver_upi_id: str
    ):
        logger.info(
            f"Receiver verification is not connected: {receiver_upi_id}"
        )

        return {
            "status": "UNAVAILABLE",
            "verified": False
        }
