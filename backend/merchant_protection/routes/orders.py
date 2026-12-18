"""Merchant order lifecycle and non-payment QR generation."""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from merchant_protection.config import ORDER_EXPIRY_MINUTES
from merchant_protection.database import get_db
from merchant_protection.models import MerchantOrder, utc_now
from merchant_protection.routes.common import current_merchant, owned_order
from merchant_protection.schemas import OrderCreate, OrderRead, OrdersPage
from merchant_protection.services.payment_service import ORDER_STATE_LOCK, expire_order_if_needed
from merchant_protection.services.qr_service import create_order_qr

router = APIRouter(prefix="/api/v1/merchant/orders", tags=["Orders"])


def as_utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


@router.post("", response_model=OrderRead, status_code=201)
def create_order(payload: OrderCreate, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    order = MerchantOrder(
        order_id=f"ORD-{uuid.uuid4().hex[:12].upper()}",
        merchant_id=merchant.merchant_id,
        product_name=payload.product_name,
        description=payload.description,
        expected_amount_paise=payload.amount_paise,
        currency="INR",
        receiver_upi_id=merchant.registered_upi_id,
        order_status="PENDING",
        payment_reference=f"PS-DEMO-{uuid.uuid4().hex[:14].upper()}",
        expires_at=utc_now() + timedelta(minutes=ORDER_EXPIRY_MINUTES),
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("", response_model=OrdersPage)
def list_orders(
    status_filter: str = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    query = db.query(MerchantOrder).filter_by(merchant_id=merchant.merchant_id)
    if status_filter:
        query = query.filter(MerchantOrder.order_status == status_filter.upper())
    total = query.count()
    items = query.order_by(MerchantOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    for item in items:
        expire_order_if_needed(item)
    db.commit()
    return {"items": [OrderRead.model_validate(item).model_dump(mode="json") for item in items],
            "page": page, "page_size": page_size, "total": total}


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: str, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    order = owned_order(db, merchant.merchant_id, order_id)
    expire_order_if_needed(order)
    db.commit()
    return order


@router.patch("/{order_id}/cancel", response_model=OrderRead)
def cancel_order(order_id: str, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    with ORDER_STATE_LOCK:
        order = owned_order(db, merchant.merchant_id, order_id)
        expire_order_if_needed(order)
        if order.order_status == "PAID":
            raise HTTPException(status_code=409, detail="A paid order cannot be cancelled")
        if order.order_status != "PENDING":
            raise HTTPException(status_code=409, detail=f"Order cannot be cancelled from {order.order_status}")
        order.order_status = "CANCELLED"
        order.updated_at = utc_now()
        db.commit()
        db.refresh(order)
        return order


@router.get("/{order_id}/qr")
def order_qr(order_id: str, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    order = owned_order(db, merchant.merchant_id, order_id)
    expire_order_if_needed(order)
    db.commit()
    if order.order_status != "PENDING":
        raise HTTPException(status_code=409, detail="QR is available only for pending orders")
    return Response(
        content=create_order_qr(order),
        media_type="image/png",
        headers={"Cache-Control": "no-store", "X-QR-Purpose": "DEMO-NO-REAL-MONEY"},
    )
