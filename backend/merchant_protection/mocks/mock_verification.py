"""Local trusted-record lookup used when Module 3 is not connected."""


def get_simulated_payment(db, transaction_reference):
    from merchant_protection.models import PaymentRecord

    record = (
        db.query(PaymentRecord)
        .filter(PaymentRecord.transaction_reference == transaction_reference)
        .first()
    )
    if record is None:
        return None
    return {
        "transaction_reference": record.transaction_reference,
        "order_id": record.order_id,
        "merchant_id": record.merchant_id,
        "sender_id": record.sender_id,
        "amount_paise": record.amount_paise,
        "receiver_upi_id": record.receiver_upi_id,
        "payment_status": record.payment_status,
        "payment_timestamp": record.payment_timestamp.isoformat(),
        "source": record.source,
        "trusted": record.source == "SIMULATED_PAYMENT_RECORD",
    }
