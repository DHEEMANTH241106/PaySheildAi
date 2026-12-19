"""Payment verification and explicit demo-only payment simulation."""
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from merchant_protection.config import DEMO_MODE
from merchant_protection.database import get_db
from merchant_protection.models import MerchantRiskAssessment, PaymentVerification
from merchant_protection.routes.common import current_merchant, owned_order
from merchant_protection.schemas import (
    PaymentStatusRead, SimulatePaymentRead, SimulatePaymentRequest,
    VerificationRead, VerifyRequest,
)
from merchant_protection.services.payment_service import ORDER_STATE_LOCK, simulate_payment, verify_payment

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


@router.post("/api/v1/merchant/orders/{order_id}/verify-screenshot")
async def verify_order_screenshot(
    order_id: str,
    file: UploadFile = File(...),
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    temp_path = None

    try:
        order = owned_order(db, merchant.merchant_id, order_id)

        from merchant_protection.services.guna_upload_service import validate_and_save_upload
        from merchant_protection.services.guna_screenshot_verification_service import verify_payment_screenshot

        upload_dir = Path(__file__).resolve().parents[1] / "uploads" / "temp"
        temp_path = await validate_and_save_upload(file, target_dir=upload_dir)

        return verify_payment_screenshot(
            db, merchant.merchant_id, order, temp_path
        )

    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Screenshot verification could not be completed.",
        )
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
        await file.close()


@router.post("/api/v1/merchant/verify-screenshot")
async def verify_screenshot_without_order(
    file: UploadFile = File(...),
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    temp_path = None
    try:
        from merchant_protection.services.guna_upload_service import validate_and_save_upload
        from merchant_protection.services.guna_screenshot_verification_service import verify_payment_screenshot
        upload_dir = Path(__file__).resolve().parents[1] / "uploads" / "temp"
        temp_path = await validate_and_save_upload(file, target_dir=upload_dir)
        result = verify_payment_screenshot(db, merchant.merchant_id, None, temp_path)

        from merchant_protection.models import ScreenshotVerificationRecord
        import hashlib, json
        image_hash = hashlib.sha256(temp_path.read_bytes()).hexdigest()
        duplicate = db.query(ScreenshotVerificationRecord).filter_by(
            merchant_id=merchant.merchant_id,
            image_sha256=image_hash,
        ).first()
        if duplicate:
            result["verification_status"] = "SUSPICIOUS"
            result["reasons"] = list(result.get("reasons", [])) + [
                "This screenshot image has already been submitted and may be reused."
            ]
            result["recommended_action"] = "REVIEW_DUPLICATE_SCREENSHOT"
            result["payment_confirmation_status"] = "UNAVAILABLE"

        db.add(ScreenshotVerificationRecord(
            verification_id=__import__("uuid").uuid4().hex,
            merchant_id=merchant.merchant_id,
            transaction_reference=result.get("transaction_reference"),
            utr=result.get("extracted_fields", {}).get("utr"),
            image_sha256=image_hash,
            verification_status=result["verification_status"],
            risk_score=result.get("risk_score"),
            reasons=json.dumps(result.get("reasons", [])),
        ))
        db.commit()

        if result["verification_status"] == "MATCHED_TO_RECORD":
            result["verification_status"] = "VERIFIED"
        elif result.get("trusted_payment_status") == "FAILED":
            result["verification_status"] = "FAILED"
        elif result["verification_status"] == "MISMATCH":
            result["verification_status"] = "SUSPICIOUS"
        elif result["verification_status"] == "NOT_FOUND":
            result["verification_status"] = "UNVERIFIED"
        elif result["verification_status"] == "PENDING":
            result["verification_status"] = "PENDING"
        elif result["verification_status"] == "INCOMPLETE":
            result["verification_status"] = "UNVERIFIED"
        elif result["verification_status"] == "FLAGGED_FOR_REVIEW":
            result["verification_status"] = "SUSPICIOUS"
        return result
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(status_code=503, detail="Screenshot verification could not be completed.")
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)
        await file.close()
