from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from database.tables import Transaction, User
from services.fraud_intelligence import FraudIntelligenceService
from services.transaction.config import logger


class SenderProfileService:
    @staticmethod
    def _no_history_profile(sender_id: str):
        return {
            "sender_id": sender_id,
            "avg_amount": 0.0,
            "recent_velocity": 0,
            "history_count": 0,
            "is_new_user": True,
            "known_receivers": [],
            "history_availability": "NO_HISTORY",
        }

    def get_sender_profile(self, db: Session, sender_id: str):
        normalized_sender_id = str(sender_id).strip()
        logger.info(f"Retrieving profile for sender: {normalized_sender_id}")

        user = None
        try:
            user_id = int(normalized_sender_id)
            user = db.query(User).filter(User.id == user_id).first()
        except ValueError:
            pass

        if user is None:
            user = db.query(User).filter(User.upi_id == normalized_sender_id).first()

        if user is None:
            return self._no_history_profile(normalized_sender_id)

        user_id = user.id

        transactions = (
            db.query(Transaction)
            .filter(Transaction.sender_id == user_id)
            .all()
        )

        amounts = [float(tx.amount) for tx in transactions]

        avg_amount = (
            sum(amounts) / len(amounts)
            if amounts else 0.0
        )

        cutoff = datetime.utcnow() - timedelta(hours=24)

        recent_velocity = (
            db.query(Transaction)
            .filter(
                Transaction.sender_id == user_id,
                Transaction.created_at >= cutoff
            )
            .count()
        )

        known_receivers = list({
            tx.receiver_upi_id for tx in transactions
        })

        return {
            "sender_id": str(user_id),
            "avg_amount": avg_amount,
            "recent_velocity": recent_velocity,
            "history_count": len(transactions),
            "is_new_user": len(transactions) == 0,
            "known_receivers": known_receivers,
            "history_availability": (
                "AVAILABLE" if transactions else "NO_HISTORY"
            )
        }


class ReceiverProfileService:

    def __init__(self):
        self.fraud_intelligence_service = FraudIntelligenceService()

    def get_receiver_risk(self, db: Session, receiver_upi_id: str):
        logger.info(f"Retrieving risk profile for receiver: {receiver_upi_id}")
        return self.fraud_intelligence_service.get_receiver_risk(
            db, receiver_upi_id
        )
