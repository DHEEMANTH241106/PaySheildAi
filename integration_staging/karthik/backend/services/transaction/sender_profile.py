from backend.services.transaction.config import logger

class SenderProfileService:
    def get_sender_profile(self, sender_id: str):
        logger.info(f"Retrieving profile for sender: {sender_id}")
        # Placeholder for profile logic
        return {
            "sender_id": sender_id,
            "avg_amount": 500.0,
            "recent_velocity": 0,
            "is_new_user": False,
            "known_receivers": []
        }

class ReceiverProfileService:
    def get_receiver_risk(self, receiver_upi_id: str):
        logger.info(f"Retrieving risk profile for receiver: {receiver_upi_id}")
        # Placeholder for reputation logic
        return {
            "receiver_upi_id": receiver_upi_id,
            "reputation_status": "NO_KNOWN_ADVERSE_EVIDENCE",
            "fraud_report_count": 0
        }
