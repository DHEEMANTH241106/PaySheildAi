from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from database.tables import PaymentRecord as CorePaymentRecord, Transaction, User
from merchant_protection.models import PaymentRecord as MerchantPaymentRecord
from services.fraud_intelligence import FraudIntelligenceService
from services.transaction.config import logger


def _to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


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
        if normalized_sender_id.isdigit():
            user = db.query(User).filter(User.id == int(normalized_sender_id)).first()
        else:
            lowered = normalized_sender_id.lower()
            user = (
                db.query(User)
                .filter(
                    or_(
                        func.lower(User.upi_id) == lowered,
                        func.lower(User.email) == lowered,
                    )
                )
                .first()
            )

        user_id = user.id

        transactions = (
            db.query(Transaction)
            .filter(Transaction.sender_id == user.id)
            .all()
            if user is not None
            else []
        )

        # Also check UPI-keyed payment records when sender_id is a UPI ID
        # (or when a matched user has an associated upi_id).
        upi_lookup = (
            normalized_sender_id.lower()
            if not normalized_sender_id.isdigit()
            else (user.upi_id.lower() if user and user.upi_id else None)
        )
        core_payments = []
        merchant_payments = []
        if upi_lookup:
            core_payments = (
                db.query(CorePaymentRecord)
                .filter(func.lower(CorePaymentRecord.payer_upi_id) == upi_lookup)
                .all()
            )
            merchant_payments = (
                db.query(MerchantPaymentRecord)
                .filter(func.lower(MerchantPaymentRecord.sender_id) == upi_lookup)
                .all()
            )

        if user is None and not core_payments and not merchant_payments:
            return self._no_history_profile(normalized_sender_id)

        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        amounts = []
        known_receivers = set()
        recent_velocity = 0
        seen_refs = set()

        for tx in transactions:
            if tx.transaction_ref:
                seen_refs.add(tx.transaction_ref)
            amounts.append(float(tx.amount))
            if tx.receiver_upi_id:
                known_receivers.add(tx.receiver_upi_id.strip().lower())
            created = _to_utc(tx.created_at)
            if created and created >= cutoff:
                recent_velocity += 1

        for pay in core_payments:
            if pay.transaction_ref and pay.transaction_ref in seen_refs:
                continue
            if pay.transaction_ref:
                seen_refs.add(pay.transaction_ref)
            amounts.append(float(pay.amount))
            if pay.receiver_upi_id:
                known_receivers.add(pay.receiver_upi_id.strip().lower())
            created = _to_utc(pay.created_at)
            if created and created >= cutoff:
                recent_velocity += 1

        for mpay in merchant_payments:
            if mpay.transaction_reference and mpay.transaction_reference in seen_refs:
                continue
            if mpay.transaction_reference:
                seen_refs.add(mpay.transaction_reference)
            amounts.append(float(mpay.amount_paise) / 100.0)
            if mpay.receiver_upi_id:
                known_receivers.add(mpay.receiver_upi_id.strip().lower())
            ts = _to_utc(mpay.payment_timestamp or mpay.created_at)
            if ts and ts >= cutoff:
                recent_velocity += 1

        avg_amount = sum(amounts) / len(amounts) if amounts else 0.0
        history_count = len(amounts)

        return {
            "sender_id": str(user.id) if (user is not None and normalized_sender_id.isdigit()) else normalized_sender_id,
            "avg_amount": avg_amount,
            "recent_velocity": recent_velocity,
            "history_count": history_count,
            "is_new_user": history_count == 0,
            "known_receivers": sorted(known_receivers),
            "history_availability": (
                "AVAILABLE" if history_count > 0 else "NO_HISTORY"
            ),
        }


class ReceiverProfileService:

    def __init__(self):
        self.fraud_intelligence_service = FraudIntelligenceService()

    def get_receiver_risk(self, db: Session, receiver_upi_id: str):
        logger.info(f"Retrieving risk profile for receiver: {receiver_upi_id}")
        return self.fraud_intelligence_service.get_receiver_risk(
            db, receiver_upi_id
        )
