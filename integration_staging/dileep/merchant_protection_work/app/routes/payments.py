"""Payment verification and explicit demo-only payment simulation."""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import DEMO_MODE
from app.database import get_db
from app.models import MerchantRiskAssessment, PaymentVerification
from app.routes.common import current_merchant, owned_order
from app.schemas import (
    PaymentStatusRead, SimulatePaymentRead, SimulatePaymentRequest,
    VerificationRead, VerifyRequest,
)
from app.services.payment_service import ORDER_STATE_LOCK, simulate_payment, verify_payment

router = APIRouter(tags=["Payment verification", "Demo simulator"])


@router.post("/api/v1/merchant/orders/{order_id}/verify", response_model=VerificationRead)
def verify_order_payment(order_id: str, payload: VerifyRequest, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    try:
        with ORDER_STATE_LOCK:
            order = owned_order(db, merchant.merchant_id, order_id)
            result = verify_payment(db, merchant.merchant_id, order, payload.transaction_reference)
            db.commit()
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        result = db.query(PaymentVerification).filter_by(
            order_id=order_id,
            transaction_reference=payload.transaction_reference,
            merchant_id=merchant.merchant_id,
        ).first()
        if not result or result.verification_status != "VERIFIED":
            raise HTTPException(status_code=503, detail="Verification could not be completed; the order remains unpaid")
        order = owned_order(db, merchant.merchant_id, order_id)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Verification could not be completed; the order remains unpaid")
    db.refresh(result)
    return {
        "verification_id": result.verification_id,
        "order_id": result.order_id,
        "transaction_reference": result.transaction_reference,
        "verification_status": result.verification_status,
        "amount_paise": result.amount_paise,
        "receiver_upi_id": result.receiver_upi_id,
        "risk_level": result.risk_level,
        "risk_reasons": _risk_reasons(db, merchant.merchant_id, order_id, result.transaction_reference),
        "reasons": json.loads(result.reasons),
        "order_status": order.order_status,
        "source": result.source,
    }


def _risk_reasons(db, merchant_id, order_id, transaction_reference):
    assessment = db.query(MerchantRiskAssessment).filter_by(
        merchant_id=merchant_id,
        order_id=order_id,
        transaction_reference=transaction_reference,
    ).order_by(MerchantRiskAssessment.created_at.desc()).first()
    return json.loads(assessment.reasons) if assessment else []


@router.get("/api/v1/merchant/orders/{order_id}/payment-status", response_model=PaymentStatusRead)
def payment_status(order_id: str, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    owned_order(db, merchant.merchant_id, order_id)
    latest = db.query(PaymentVerification).filter_by(
        merchant_id=merchant.merchant_id, order_id=order_id
    ).order_by(PaymentVerification.created_at.desc()).first()
    return {"order_id": order_id, "verification_status": latest.verification_status if latest else "UNVERIFIED",
            "transaction_reference": latest.transaction_reference if latest else None}


@router.post("/api/v1/demo/payments/simulate", response_model=SimulatePaymentRead)
def simulate(payload: SimulatePaymentRequest, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    if not DEMO_MODE:
        raise HTTPException(status_code=404, detail="Demo payment simulation is disabled")
    try:
        with ORDER_STATE_LOCK:
            order = owned_order(db, merchant.merchant_id, payload.order_id)
            result = simulate_payment(db, merchant.merchant_id, order, payload.scenario,
                                      payload.transaction_reference, payload.amount_paise)
            db.commit()
        return result
    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))
