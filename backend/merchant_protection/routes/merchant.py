"""Merchant registration and own-profile endpoints."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from merchant_protection.database import get_db
from merchant_protection.models import Merchant
from merchant_protection.routes.common import current_merchant
from merchant_protection.schemas import MerchantCreate, MerchantPatch, MerchantRead

router = APIRouter(prefix="/api/v1/merchant", tags=["Merchant profile"])


@router.post("/register", response_model=MerchantRead, status_code=status.HTTP_201_CREATED)
def register_merchant(payload: MerchantCreate, db: Session = Depends(get_db)):
    merchant = Merchant(
        merchant_id=str(uuid.uuid4()),
        **payload.model_dump(),
    )
    db.add(merchant)
    try:
        db.commit()
        db.refresh(merchant)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="User, email, or demonstration UPI ID is already registered")
    return merchant


@router.get("/profile", response_model=MerchantRead)
def get_profile(merchant=Depends(current_merchant)):
    return merchant


@router.patch("/profile", response_model=MerchantRead)
def patch_profile(payload: MerchantPatch, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None:
            setattr(merchant, field, value)
    try:
        db.commit()
        db.refresh(merchant)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered")
    return merchant
