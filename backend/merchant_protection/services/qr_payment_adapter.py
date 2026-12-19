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


def _aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def match_demo_payment(db: Session, session: QrPaymentSession) -> dict | None:
    """Match a trusted demo PaymentRecord to an unexpired QR session exactly."""
    now = datetime.now(timezone.utc)
    expires = _aware_utc(session.expires_at)
    created = _aware_utc(session.created_at)
    if expires is None or now >= expires or session.payment_status == "SUCCESS":
        return None

    # Do not match payments already consumed by another QR session.
    used_refs = {
        ref
        for (ref,) in db.query(QrPaymentSession.transaction_id)
        .filter(
            QrPaymentSession.merchant_id == session.merchant_id,
            QrPaymentSession.session_id != session.session_id,
            QrPaymentSession.transaction_id.isnot(None),
        )
        .all()
    }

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
        if payment.transaction_reference in used_refs:
            continue
        # Never let an older or future-dated unrelated payment auto-complete
        # a generic QR session that has no order_id or transaction_reference.
        payment_ts = _aware_utc(payment.payment_timestamp or payment.created_at)
        if not session.transaction_reference and not session.order_id:
            if payment.order_id is not None:
                continue
            if created is not None and payment_ts is not None and not (created <= payment_ts <= now):
                continue
        if not _same_merchant_and_receiver(payment, session):
            continue
        if not _amount_matches(payment, session):
            continue
        return {
            "transaction_id": payment.transaction_reference,
            "received_amount_paise": payment.amount_paise,
            "payment_timestamp": _aware_utc(payment.payment_timestamp),
            "verification_status": "VERIFIED",
            "source": "SIMULATED_PAYMENT_RECORD",
        }
    return None
