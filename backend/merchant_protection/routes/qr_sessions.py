import hashlib
import re
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from merchant_protection.database import get_db
from merchant_protection.models import MerchantOrder, QrPaymentSession, QrSessionAuditLog
from merchant_protection.routes.common import current_merchant
from merchant_protection.schemas import QrNotificationVerifyRequest, QrSessionCreate, QrSessionRead
from merchant_protection.services.qr_payment_adapter import match_demo_payment
from services.communication.payment_message_extractor import extract_payment_confirmation_message

router = APIRouter(tags=["Dynamic QR sessions"])


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _log_qr_audit(
    db: Session,
    session: QrPaymentSession,
    event_type: str,
    confirmation_method: str | None = None,
    detail: str | None = None,
) -> None:
    db.add(
        QrSessionAuditLog(
            log_id=str(uuid.uuid4()),
            session_id=session.session_id,
            merchant_id=session.merchant_id,
            event_type=event_type,
            confirmation_method=confirmation_method,
            detail=detail,
        )
    )


def _mark_associated_order_paid(db: Session, session: QrPaymentSession) -> None:
    if not session.order_id:
        return
    order = db.query(MerchantOrder).filter_by(
        order_id=session.order_id,
        merchant_id=session.merchant_id,
    ).first()
    if order and order.order_status != "PAID":
        order.order_status = "PAID"


def _serialize_qr_status(db: Session, session: QrPaymentSession) -> dict:
    now = datetime.now(timezone.utc)
    expires = _aware(session.expires_at)
    if session.payment_status != "SUCCESS" and now >= expires:
        if session.payment_status != "EXPIRED":
            session.payment_status = "EXPIRED"
            session.expiry_reason = session.expiry_reason or "TIMEOUT"
            session.updated_at = now
            _log_qr_audit(db, session, "EXPIRED", detail="QR validity period completed")
            db.commit()
    elif session.payment_status in {"PENDING", "FAILED"}:
        confirmation = match_demo_payment(db, session)
        if confirmation:
            session.payment_status = "SUCCESS"
            session.transaction_id = confirmation["transaction_id"]
            session.received_amount_paise = confirmation["received_amount_paise"]
            session.payment_timestamp = confirmation["payment_timestamp"]
            session.verification_status = confirmation["verification_status"]
            session.confirmation_method = session.confirmation_method or "MANUAL_DEMO"
            session.expiry_reason = "PAYMENT_RECEIVED"
            # Expire/invalidate QR immediately once payment succeeds, even if timer remained.
            session.expires_at = min(expires, now)
            session.updated_at = now
            _mark_associated_order_paid(db, session)
            _log_qr_audit(
                db,
                session,
                "PAYMENT_RECEIVED",
                confirmation_method=session.confirmation_method,
                detail=f"Transaction {session.transaction_id}",
            )
            db.commit()
    elif session.payment_status == "SUCCESS" and expires > now:
        session.expires_at = now
        session.expiry_reason = session.expiry_reason or "PAYMENT_RECEIVED"
        session.updated_at = now
        db.commit()
    return {
        "session_id": session.session_id,
        "merchant_upi_id": session.merchant_upi_id,
        "merchant_name": session.merchant_name,
        "amount_paise": session.amount_paise,
        "currency": session.currency,
        "order_id": session.order_id,
        "order_reference": session.order_reference,
        "transaction_reference": session.transaction_reference,
        "upi_uri": session.upi_uri,
        "payment_status": session.payment_status,
        "transaction_id": session.transaction_id,
        "received_amount_paise": session.received_amount_paise,
        "payment_timestamp": _aware(session.payment_timestamp) if session.payment_timestamp else None,
        "verification_status": session.verification_status,
        "confirmation_method": session.confirmation_method,
        "notification_evidence_status": session.notification_evidence_status,
        "expiry_reason": session.expiry_reason,
        "created_at": _aware(session.created_at),
        "expires_at": _aware(session.expires_at),
    }


@router.post("/api/v1/merchant/qr-sessions", response_model=QrSessionRead, status_code=201)
def create_qr_session(
    payload: QrSessionCreate,
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    currency = payload.currency.upper()
    if currency != "INR":
        raise HTTPException(status_code=422, detail="DEMO UPI QR currency must be INR")

    params = {"pa": payload.merchant_upi_id}
    if payload.merchant_name:
        params["pn"] = payload.merchant_name
    if payload.amount_paise:
        params["am"] = str(payload.amount_paise / 100)
    if payload.transaction_reference:
        params["tr"] = payload.transaction_reference
    elif payload.order_reference:
        params["tr"] = payload.order_reference
    if payload.description:
        params["tn"] = payload.description
    params["cu"] = "INR"

    now = datetime.now(timezone.utc)
    session_id = str(uuid.uuid4())
    validity_seconds = (
        payload.validity_seconds
        if payload.validity_seconds is not None
        else payload.validity_minutes * 60
    )
    session = QrPaymentSession(
        session_id=session_id,
        merchant_id=merchant.merchant_id,
        merchant_upi_id=payload.merchant_upi_id,
        merchant_name=payload.merchant_name,
        amount_paise=payload.amount_paise,
        currency="INR",
        order_id=payload.order_id,
        order_reference=payload.order_reference,
        transaction_reference=payload.transaction_reference,
        description=payload.description,
        upi_uri=f"upi://pay?{urlencode(params)}",
        payment_status="PENDING",
        created_at=now,
        expires_at=now + timedelta(seconds=validity_seconds),
    )
    db.add(session)
    _log_qr_audit(db, session, "ACTIVE", detail=f"Created with {validity_seconds}s validity")
    db.commit()
    db.refresh(session)
    return _serialize_qr_status(db, session)


@router.get("/api/v1/merchant/qr-sessions/{session_id}", response_model=QrSessionRead)
def get_qr_session(
    session_id: str,
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    session = db.query(QrPaymentSession).filter_by(
        session_id=session_id,
        merchant_id=merchant.merchant_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="QR session not found")
    return _serialize_qr_status(db, session)


@router.post("/api/v1/merchant/qr-sessions/{session_id}/demo-confirm", response_model=QrSessionRead)
def demo_confirm_qr_session(
    session_id: str,
    scenario: str = "SUCCESS",
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    session = db.query(QrPaymentSession).filter_by(
        session_id=session_id,
        merchant_id=merchant.merchant_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="QR session not found")

    current = _serialize_qr_status(db, session)
    if current["payment_status"] == "EXPIRED":
        raise HTTPException(status_code=409, detail="QR session has expired")
    if current["payment_status"] == "SUCCESS":
        return current
    if scenario not in {"SUCCESS", "PENDING", "FAILED"}:
        raise HTTPException(status_code=422, detail="Scenario must be SUCCESS, PENDING or FAILED")

    if scenario == "FAILED":
        session.payment_status = "FAILED"
        session.verification_status = "FAILED_DEMO_PAYMENT"
        db.commit()
        db.refresh(session)
        return _serialize_qr_status(db, session)

    if scenario == "PENDING":
        session.payment_status = "PENDING"
        session.verification_status = "PENDING"
        db.commit()
        db.refresh(session)
        return _serialize_qr_status(db, session)

    from merchant_protection.models import PaymentRecord
    reference = session.transaction_reference or f"DEMO-QR-{uuid.uuid4().hex[:16].upper()}"
    existing = db.query(PaymentRecord).filter_by(
        merchant_id=merchant.merchant_id,
        transaction_reference=reference,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="This payment reference was already confirmed")

    payment = PaymentRecord(
        payment_id=str(uuid.uuid4()),
        transaction_reference=reference,
        order_id=session.order_id,
        merchant_id=merchant.merchant_id,
        sender_id="demo-sender",
        receiver_upi_id=session.merchant_upi_id,
        amount_paise=session.amount_paise or 100,
        currency=session.currency,
        payment_status="SUCCESS",
        source="SIMULATED_PAYMENT_RECORD",
        payment_timestamp=datetime.now(timezone.utc),
    )
    db.add(payment)
    db.commit()

    session.transaction_reference = reference
    session.confirmation_method = "MANUAL_DEMO"
    session.expiry_reason = "PAYMENT_RECEIVED"
    db.commit()
    return _serialize_qr_status(db, session)


def _extract_notification_payment(text: str) -> dict:
    parsed = extract_payment_confirmation_message(text)
    if not parsed["is_payment_received"]:
        raise HTTPException(status_code=422, detail=parsed["reason"])
    if parsed["amount_paise"] is None:
        raise HTTPException(
            status_code=422,
            detail="POTENTIAL PAYMENT DETECTED – MANUAL VERIFICATION REQUIRED: amount missing.",
        )
    return {
        "amount_paise": parsed["amount_paise"],
        "reference": parsed["reference"],
        "upi_ids": parsed["upi_ids"],
    }


@router.post("/api/v1/merchant/qr-sessions/{session_id}/verify-notification", response_model=QrSessionRead)
def verify_qr_payment_notification(
    session_id: str,
    payload: QrNotificationVerifyRequest,
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    session = db.query(QrPaymentSession).filter_by(
        session_id=session_id,
        merchant_id=merchant.merchant_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="QR session not found")

    current = _serialize_qr_status(db, session)
    if current["payment_status"] == "EXPIRED":
        raise HTTPException(status_code=409, detail="QR session has expired")
    if current["payment_status"] == "SUCCESS":
        return current

    extracted = _extract_notification_payment(payload.notification_text)
    if session.amount_paise is not None and abs(extracted["amount_paise"] - session.amount_paise) > 1:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Notification amount (₹{extracted['amount_paise'] / 100:.2f}) does not match "
                f"QR amount (₹{session.amount_paise / 100:.2f})."
            ),
        )
    if (
        session.transaction_reference
        and extracted["reference"]
        and extracted["reference"].strip().casefold() != session.transaction_reference.strip().casefold()
    ):
        raise HTTPException(
            status_code=422,
            detail="Notification transaction reference does not match the active QR reference.",
        )

    from merchant_protection.models import PaymentRecord
    now = datetime.now(timezone.utc)
    reference = (
        extracted["reference"]
        or session.transaction_reference
        or f"NOTIF-QR-{uuid.uuid4().hex[:14].upper()}"
    )
    existing = db.query(PaymentRecord).filter_by(
        merchant_id=merchant.merchant_id,
        transaction_reference=reference,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="This notification transaction reference was already used")

    payment = PaymentRecord(
        payment_id=str(uuid.uuid4()),
        transaction_reference=reference,
        order_id=session.order_id,
        merchant_id=merchant.merchant_id,
        sender_id="notification-prototype",
        receiver_upi_id=session.merchant_upi_id,
        amount_paise=extracted["amount_paise"],
        currency=session.currency,
        payment_status="SUCCESS",
        source="NOTIFICATION_EXTRACTED_PROTOTYPE",
        payment_timestamp=now,
    )
    db.add(payment)
    session.transaction_reference = reference
    session.payment_status = "SUCCESS"
    session.transaction_id = reference
    session.received_amount_paise = extracted["amount_paise"]
    session.payment_timestamp = now
    session.verification_status = "VERIFIED_BY_NOTIFICATION"
    session.confirmation_method = "NOTIFICATION_MATCH"
    session.notification_evidence_status = "PAYMENT_NOTIFICATION_MATCHED"
    session.expiry_reason = "PAYMENT_RECEIVED"
    session.expires_at = now
    session.updated_at = now
    _mark_associated_order_paid(db, session)
    _log_qr_audit(
        db,
        session,
        "PAYMENT_RECEIVED",
        confirmation_method="NOTIFICATION_MATCH",
        detail=f"Matched notification reference {reference}",
    )
    db.commit()
    db.refresh(session)
    return _serialize_qr_status(db, session)
