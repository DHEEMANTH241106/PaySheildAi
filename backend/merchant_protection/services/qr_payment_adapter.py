"""Demo adapter for QR-session payment confirmations.

Real payment providers should implement the same methods and provide a trusted
webhook source, signature verification and idempotency.
"""
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from merchant_protection.models import PaymentRecord, QrPaymentSession


def _same_merchant_and_receiver(payment: PaymentRecord, session: QrPaymentSession) -> bool:
    if payment.merchant_id != session.merchant_id:
        return False
    return payment.receiver_upi_id.strip().casefold() == session.merchant_upi_id.strip().casefold()


def _amount_matches(payment: PaymentRecord, session: QrPaymentSession) -> bool:
    return session.amount_paise is None or payment.amount_paise == session.amount_paise


def match_demo_payment(db: Session, session: QrPaymentSession) -> dict | None:
    """Match a trusted demo PaymentRecord to an unexpired QR session exactly."""
    now = datetime.now(timezone.utc)
    expires = session.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if now >= expires or session.payment_status == "SUCCESS":
        return None

    candidates = db.query(PaymentRecord).filter(
        PaymentRecord.merchant_id == session.merchant_id,
        PaymentRecord.payment_status == "SUCCESS",
    )
    if session.transaction_reference:
        candidates = candidates.filter(
            PaymentRecord.transaction_reference == session.transaction_reference
        )
    if session.order_id:
        candidates = candidates.filter(PaymentRecord.order_id == session.order_id)

    for payment in candidates.all():
        if not _same_merchant_and_receiver(payment, session):
            continue
        if not _amount_matches(payment, session):
            continue
        return {
            "transaction_id": payment.transaction_reference,
            "received_amount_paise": payment.amount_paise,
            "payment_timestamp": payment.payment_timestamp,
            "verification_status": "VERIFIED",
            "source": "SIMULATED_PAYMENT_RECORD",
        }
    return None
