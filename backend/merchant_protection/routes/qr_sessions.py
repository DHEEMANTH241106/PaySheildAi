import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from merchant_protection.database import get_db
from merchant_protection.models import QrPaymentSession
from merchant_protection.routes.common import current_merchant
from merchant_protection.schemas import QrSessionCreate, QrSessionRead
from merchant_protection.services.qr_payment_adapter import match_demo_payment

router = APIRouter(tags=["Dynamic QR sessions"])


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _serialize_qr_status(db: Session, session: QrPaymentSession) -> dict:
    now = datetime.now(timezone.utc)
    expires = _aware(session.expires_at)
    if session.payment_status != "SUCCESS" and now >= expires:
        session.payment_status = "EXPIRED"
        session.updated_at = now
        db.commit()
    elif session.payment_status in {"PENDING", "FAILED"}:
        confirmation = match_demo_payment(db, session)
        if confirmation:
            session.payment_status = "SUCCESS"
            session.transaction_id = confirmation["transaction_id"]
            session.received_amount_paise = confirmation["received_amount_paise"]
            session.payment_timestamp = confirmation["payment_timestamp"]
            session.verification_status = confirmation["verification_status"]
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
        "payment_timestamp": session.payment_timestamp,
        "verification_status": session.verification_status,
        "created_at": session.created_at,
        "expires_at": session.expires_at,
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
        expires_at=now + timedelta(minutes=payload.validity_minutes),
    )
    db.add(session)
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
    db.commit()
    return _serialize_qr_status(db, session)
