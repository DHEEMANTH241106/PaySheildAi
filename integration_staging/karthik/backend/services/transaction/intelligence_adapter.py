from backend.services.transaction.config import logger

class IntelligenceAdapter:
    def get_fraud_intelligence(self, receiver_upi_id: str):
        logger.info(f"Querying fraud intelligence for receiver: {receiver_upi_id}")
        # Mock intelligence service
        return {
            "status": "AVAILABLE",
            "signals": [],
            "validated_reports": 0,
            "verified_reports": 0
        }

    def get_receiver_verification(self, receiver_upi_id: str):
        logger.info(f"Querying verification for receiver: {receiver_upi_id}")
        # Mock verification service
        return {
            "status": "UNKNOWN",
            "verified": False
        }
