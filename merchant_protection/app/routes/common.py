"""Shared request dependencies."""
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Merchant


def current_merchant(
    x_merchant_id: str = Header(..., alias="X-Merchant-ID"),
    db: Session = Depends(get_db),
):
    merchant = db.query(Merchant).filter_by(merchant_id=x_merchant_id, is_active=True).first()
    if not merchant:
        raise HTTPException(status_code=401, detail="A valid X-Merchant-ID is required")
    return merchant


def owned_order(db, merchant_id, order_id):
    from app.models import MerchantOrder

    order = db.query(MerchantOrder).filter_by(order_id=order_id, merchant_id=merchant_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
