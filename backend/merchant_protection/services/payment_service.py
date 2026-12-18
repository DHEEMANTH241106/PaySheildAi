"""Payment verification and controlled simulation business logic."""
import json
import uuid
from datetime import datetime, timedelta, timezone
from threading import RLock

from sqlalchemy.exc import IntegrityError

from merchant_protection.integrations.transaction_risk_service import assess_transaction
from merchant_protection.integrations.verification_service import get_trusted_payment
from merchant_protection.models import (
    MerchantOrder, MerchantRiskAssessment, PaymentRecord, PaymentVerification, utc_now
)
from merchant_protection.services.alert_service import create_alert, record_intelligence_event

VERIFICATION_ALERTS = {
    "NOT_FOUND": ("PAYMENT_NOT_VERIFIED", "MEDIUM", "No trusted payment record was found. Verify the incoming payment before delivering goods."),
    "AMOUNT_MISMATCH": ("AMOUNT_MISMATCH", "HIGH", "The recorded payment amount does not match the order amount. Do not deliver goods until it is resolved."),
    "RECEIVER_MISMATCH": ("RECEIVER_MISMATCH", "HIGH", "The payment was sent to a different receiver than the registered merchant account."),
    "DUPLICATE_REFERENCE": ("DUPLICATE_PAYMENT", "HIGH", "This transaction reference is already linked to another order. Review before taking action."),
    "ORDER_MISMATCH": ("PAYMENT_NOT_VERIFIED", "HIGH", "The trusted payment record is associated with a different order. Do not treat this claim as paid."),
    "PAYMENT_FAILED": ("PAYMENT_FAILED", "MEDIUM", "The trusted payment record shows a failed payment."),
    "PENDING": ("PAYMENT_NOT_VERIFIED", "LOW", "The trusted payment is still pending. Wait for a final payment status."),
    "REVIEW_REQUIRED": ("SUSPICIOUS_TRANSACTION", "HIGH", "Payment needs manual review because the order is cancelled, expired, or its details do not match."),
    "ORDER_EXPIRED": ("PAYMENT_NOT_VERIFIED", "MEDIUM", "This order expired before payment verification. Review the late payment."),
    "VERIFICATION_UNAVAILABLE": ("VERIFICATION_UNAVAILABLE", "MEDIUM", "The verification service is unavailable. The order remains unpaid."),
}
ORDER_STATE_LOCK = RLock()


def expire_order_if_needed(order):
    now = utc_now()
    expires = order.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if order.order_status == "PENDING" and expires <= now:
        order.order_status = "EXPIRED"
        order.updated_at = now


def _save_verification(db, merchant_id, order, reference, status, payment=None, reasons=None, risk=None):
    previous = (
        db.query(PaymentVerification)
        .filter_by(order_id=order.order_id, transaction_reference=reference)
        .first()
    )
    if previous:
        result = previous
    else:
        result = PaymentVerification(
            verification_id=str(uuid.uuid4()),
            merchant_id=merchant_id,
            order_id=order.order_id,
            transaction_reference=reference,
        )
        db.add(result)
    result.verification_status = status
    result.amount_paise = payment.get("amount_paise") if payment else None
    result.receiver_upi_id = payment.get("receiver_upi_id") if payment else None
    result.reasons = json.dumps(reasons or [])
    result.source = (payment.get("source") or "TRUSTED_PAYMENT_SERVICE") if payment else "MOCK_VERIFICATION_ADAPTER"
    result.risk_level = risk.get("risk_level") if risk else None
    return result


def verify_payment(db, merchant_id: str, order: MerchantOrder, reference: str):
    """Verify from trusted records; caller commits atomically after all checks."""
    expire_order_if_needed(order)
    same = (
        db.query(PaymentVerification)
        .filter_by(order_id=order.order_id, transaction_reference=reference)
        .first()
    )
    if same and same.verification_status == "VERIFIED":
        return same

    try:
        payment = get_trusted_payment(db, order.order_id, reference)
    except Exception:
        payment = {"unavailable": True}
    if payment is None:
        result = _save_verification(db, merchant_id, order, reference, "NOT_FOUND")
        _alert_and_event(db, merchant_id, order, reference, "NOT_FOUND", "No trusted payment record was found.")
        return result
    if not isinstance(payment, dict):
        payment = {"unavailable": True}
    if payment.get("unavailable"):
        result = _save_verification(db, merchant_id, order, reference, "VERIFICATION_UNAVAILABLE", reasons=["Verification service is unavailable"])
        _alert_and_event(db, merchant_id, order, reference, "VERIFICATION_UNAVAILABLE", "Verification service is unavailable.")
        return result

    # External adapters must assert a trusted provider source before they can verify.
    trusted = payment.get("trusted") is True or payment.get("source") == "SIMULATED_PAYMENT_RECORD"
    if not trusted:
        result = _save_verification(db, merchant_id, order, reference, "VERIFICATION_UNAVAILABLE", payment, ["Untrusted verification source"])
        _alert_and_event(db, merchant_id, order, reference, "VERIFICATION_UNAVAILABLE", "The verification source was not trusted.")
        return result

    used_elsewhere = (
        db.query(PaymentVerification)
        .filter(
            PaymentVerification.transaction_reference == reference,
            PaymentVerification.order_id != order.order_id,
            PaymentVerification.verification_status == "VERIFIED",
        )
        .first()
    )
    if used_elsewhere or payment.get("merchant_id") != merchant_id:
        result = _save_verification(db, merchant_id, order, reference, "DUPLICATE_REFERENCE", payment, ["Reference belongs to another order or merchant"])
        _alert_and_event(db, merchant_id, order, reference, "DUPLICATE_REFERENCE", "A transaction reference was presented for a different order.")
        return result
    if payment.get("order_id") != order.order_id:
        result = _save_verification(db, merchant_id, order, reference, "ORDER_MISMATCH", payment, ["Payment record belongs to a different order"])
        _alert_and_event(db, merchant_id, order, reference, "ORDER_MISMATCH", "Payment record belongs to a different order.")
        return result

    status = "VERIFIED"
    reasons = []
    timestamp = payment.get("payment_timestamp")
    try:
        paid_at = datetime.fromisoformat(timestamp) if isinstance(timestamp, str) else timestamp
        if not paid_at:
            status = "REVIEW_REQUIRED"
            reasons.append("Payment timestamp is missing")
        if paid_at and paid_at.tzinfo is None:
            paid_at = paid_at.replace(tzinfo=timezone.utc)
        created = order.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if paid_at and (paid_at < created - timedelta(minutes=5) or paid_at > utc_now() + timedelta(minutes=5)):
            status = "REVIEW_REQUIRED"
            reasons.append("Payment timestamp falls outside the acceptable order time window")
    except (TypeError, ValueError):
        status = "REVIEW_REQUIRED"
        reasons.append("Payment timestamp could not be validated")

    if order.order_status in {"CANCELLED", "EXPIRED"}:
        status = "ORDER_EXPIRED" if order.order_status == "EXPIRED" else "REVIEW_REQUIRED"
        reasons.append("Payment arrived for a cancelled or expired order")
    elif payment.get("payment_status") == "PENDING":
        status = "PENDING"
    elif payment.get("payment_status") == "FAILED":
        status = "PAYMENT_FAILED"
    elif payment.get("payment_status") != "SUCCESS":
        status = "REVIEW_REQUIRED"
        reasons.append("Payment status is not a recognized successful status")
    elif payment.get("amount_paise") != order.expected_amount_paise:
        status = "AMOUNT_MISMATCH"
        reasons.append("Recorded amount differs from expected order amount")
    elif not isinstance(payment.get("receiver_upi_id"), str) or payment["receiver_upi_id"].casefold() != order.receiver_upi_id.casefold():
        status = "RECEIVER_MISMATCH"
        reasons.append("Recorded receiver differs from merchant registered UPI ID")
    elif order.order_status == "PAID":
        status = "DUPLICATE_REFERENCE"
        reasons.append("Order has already been paid")

    risk = None
    risk_level = None
    sender_id = payment.get("sender_id", "")
    try:
        risk = assess_transaction(
            db=db,
            transaction_reference=reference,
            sender_id=str(sender_id or ""),
            amount_paise=int(payment.get("amount_paise") or 0),
            receiver_upi_id=str(payment.get("receiver_upi_id") or ""),
            payment_timestamp=timestamp,
        )
    except Exception:
        risk = None
    if not isinstance(risk, dict):
        risk = None
    if isinstance(risk, dict) and isinstance(risk.get("risk_level"), str) and risk["risk_level"] in {"LOW", "MEDIUM", "HIGH"}:
        try:
            risk_level = risk["risk_level"]
            risk_score = max(0, min(100, int(risk.get("risk_score", 0))))
            risk_reasons = risk.get("reasons", [])
            if not isinstance(risk_reasons, list):
                risk_reasons = []
            risk_reasons = [str(reason) for reason in risk_reasons]
            db.add(MerchantRiskAssessment(
                assessment_id=str(uuid.uuid4()),
                merchant_id=merchant_id,
                order_id=order.order_id,
                transaction_reference=reference,
                risk_level=risk_level,
                risk_score=risk_score,
                reasons=json.dumps(risk_reasons),
                recommended_action=str(risk.get("recommended_action", "REVIEW")),
                service_reference=str(risk["source"]) if risk.get("source") is not None else None,
            ))
        except (TypeError, ValueError):
            risk_level = None
            risk = None

    result = _save_verification(db, merchant_id, order, reference, status, payment, reasons, risk)
    if status == "VERIFIED":
        # Risk is an independent signal: a high score never changes credited status.
        order.order_status = "PAID"
        order.updated_at = utc_now()
        if risk_level == "HIGH":
            create_alert(db, merchant_id, order.order_id, "SUSPICIOUS_TRANSACTION", "HIGH",
                         "The payment is verified, but a separate risk signal recommends review. Payment status remains successful.",
                         f"risk:{order.order_id}:{reference}")
            record_intelligence_event(db, merchant_id, order.order_id, "HIGH_RISK_TRANSACTION", "HIGH",
                                      "Risk service returned a HIGH transaction risk score.", f"risk:{reference}")
    else:
        _alert_and_event(db, merchant_id, order, reference, status, "; ".join(reasons) or status.replace("_", " ").title())
    return result


def _alert_and_event(db, merchant_id, order, reference, status, description):
    details = VERIFICATION_ALERTS.get(status)
    if details:
        alert_type, severity, message = details
        create_alert(db, merchant_id, order.order_id, alert_type, severity, message, f"{order.order_id}:{reference}:{status}")
    if status in {"AMOUNT_MISMATCH", "RECEIVER_MISMATCH", "DUPLICATE_REFERENCE", "ORDER_MISMATCH", "REVIEW_REQUIRED"}:
        record_intelligence_event(db, merchant_id, order.order_id, status, "HIGH", description, f"{order.order_id}:{reference}:{status}")


def simulate_payment(db, merchant_id: str, order: MerchantOrder, scenario: str, reference=None, amount_paise=None):
    """Create only server-side fake payment records when demo mode is enabled."""
    if scenario == "MISSING":
        return {"created": False, "scenario": scenario, "transaction_reference": reference}
    if scenario in {"DUPLICATE", "PREVIOUSLY_USED"}:
        if not reference:
            previous = db.query(PaymentRecord).filter_by(merchant_id=merchant_id).first()
            reference = previous.transaction_reference if previous else None
        if not reference:
            raise ValueError("No previous demo payment reference is available to reuse")
        return {"created": False, "scenario": scenario, "transaction_reference": reference}
    expire_order_if_needed(order)
    if order.order_status != "PENDING":
        raise ValueError("Only a pending, non-expired order can receive a simulated payment")

    actual_reference = reference or f"DEMO-TXN-{uuid.uuid4().hex[:16].upper()}"
    if db.query(PaymentRecord).filter_by(transaction_reference=actual_reference).first():
        return {"created": False, "scenario": "DUPLICATE", "transaction_reference": actual_reference}
    paid_amount = amount_paise or order.expected_amount_paise
    receiver = order.receiver_upi_id
    if scenario == "INCORRECT_AMOUNT":
        paid_amount = amount_paise or max(1, order.expected_amount_paise // 10)
    if scenario == "INCORRECT_RECEIVER":
        receiver = "wrong-demo@upi"
    status = scenario if scenario in {"SUCCESS", "PENDING", "FAILED"} else "SUCCESS"
    payment = PaymentRecord(
        payment_id=str(uuid.uuid4()),
        transaction_reference=actual_reference,
        order_id=order.order_id,
        merchant_id=merchant_id,
        sender_id="demo-high-risk" if scenario == "HIGH_RISK" else "demo-customer",
        receiver_upi_id=receiver,
        amount_paise=paid_amount,
        currency=order.currency,
        payment_status=status,
        source="SIMULATED_PAYMENT_RECORD",
    )
    db.add(payment)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return {"created": False, "scenario": "DUPLICATE", "transaction_reference": actual_reference}
    return {
        "created": True,
        "scenario": scenario,
        "transaction_reference": actual_reference,
        "payment_status": status,
        "amount_paise": paid_amount,
        "receiver_upi_id": receiver,
        "source": payment.source,
    }
