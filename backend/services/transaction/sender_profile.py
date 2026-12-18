from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from database.tables import Transaction, User, ReceiverRiskProfile
from services.transaction.config import logger


class SenderProfileService:

    def get_sender_profile(self, db: Session, sender_id: str):
        logger.info(f"Retrieving profile for sender: {sender_id}")

        try:
            user_id = int(sender_id)
        except (TypeError, ValueError):
            raise ValueError("sender_id must be a valid numeric users.id")

        user = db.query(User).filter(User.id == user_id).first()

        if user is None:
            raise ValueError("Sender does not exist in the users table")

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

    def get_receiver_risk(self, db: Session, receiver_upi_id: str):
        logger.info(f"Retrieving risk profile for receiver: {receiver_upi_id}")

        profile = (
            db.query(ReceiverRiskProfile)
            .filter(
                ReceiverRiskProfile.receiver_upi_id == receiver_upi_id
            )
            .first()
        )

        if profile is None:
            return {
                "receiver_upi_id": receiver_upi_id,
                "reputation_status": "NO_KNOWN_ADVERSE_EVIDENCE",
                "fraud_report_count": 0,
                "validated_reports": 0,
                "risk_score": 0.0
            }

        total_reports = profile.total_reports or 0
        validated_reports = profile.validated_reports or 0

        if validated_reports > 0:
            reputation_status = "CONFIRMED_FRAUD_SIGNAL"
        elif total_reports > 0:
            reputation_status = "SUSPICIOUS"
        else:
            reputation_status = "NO_KNOWN_ADVERSE_EVIDENCE"

        return {
            "receiver_upi_id": receiver_upi_id,
            "reputation_status": reputation_status,
            "fraud_report_count": total_reports,
            "validated_reports": validated_reports,
            "risk_score": float(profile.risk_score or 0.0)
        }
