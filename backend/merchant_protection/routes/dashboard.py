"""Merchant-owned dashboard, filtered transaction history and CSV export."""
import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from merchant_protection.database import get_db
from merchant_protection.models import MerchantAlert, MerchantOrder, PaymentVerification
from merchant_protection.routes.common import current_merchant
from merchant_protection.schemas import DashboardRead, TransactionsPage

router = APIRouter(prefix="/api/v1/merchant", tags=["Dashboard and transactions"])
INDIA = ZoneInfo("Asia/Kolkata")


def _transaction_query(db, merchant_id):
    return (
        db.query(PaymentVerification, MerchantOrder)
        .join(MerchantOrder, MerchantOrder.order_id == PaymentVerification.order_id)
        .filter(PaymentVerification.merchant_id == merchant_id)
    )


def _filtered(query, q, start_date, end_date, payment_status, verification_status):
    if q:
        needle = f"%{q}%"
        query = query.filter(
            (MerchantOrder.order_id.ilike(needle))
            | (PaymentVerification.transaction_reference.ilike(needle))
        )
    if start_date:
        query = query.filter(
            PaymentVerification.created_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc)
        )
    if end_date:
        query = query.filter(
            PaymentVerification.created_at < datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
        )
    if verification_status:
        query = query.filter(PaymentVerification.verification_status == verification_status.upper())
    if payment_status:
        payment_filter = {
            "SUCCESS": "VERIFIED",
            "FAILED": "PAYMENT_FAILED",
            "PENDING": "PENDING",
        }.get(payment_status.upper(), payment_status.upper())
        query = query.filter(PaymentVerification.verification_status == payment_filter)
    return query


def _row(verification, order):
    return {
        "order_id": order.order_id,
        "transaction_reference": verification.transaction_reference,
        "expected_amount_paise": order.expected_amount_paise,
        "received_amount_paise": verification.amount_paise,
        "payment_status": "SUCCESS" if verification.verification_status == "VERIFIED" else verification.verification_status,
        "verification_status": verification.verification_status,
        "risk_level": verification.risk_level,
        "date_time": verification.created_at.isoformat(),
    }


@router.get("/dashboard", response_model=DashboardRead)
def dashboard(merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    orders = db.query(MerchantOrder).filter_by(merchant_id=merchant.merchant_id).all()
    verifications = db.query(PaymentVerification).filter_by(merchant_id=merchant.merchant_id).all()
    verified = [v for v in verifications if v.verification_status == "VERIFIED"]
    recent_pairs = _transaction_query(db, merchant.merchant_id).order_by(
        PaymentVerification.created_at.desc()
    ).limit(8).all()
    recent_alerts = db.query(MerchantAlert).filter_by(merchant_id=merchant.merchant_id).order_by(
        MerchantAlert.created_at.desc()
    ).limit(8).all()
    now_local = datetime.now(INDIA)
    today_total = 0
    month_total = 0
    for verification in verified:
        created = verification.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=ZoneInfo("UTC"))
        local_time = created.astimezone(INDIA)
        amount = verification.amount_paise or 0
        if local_time.date() == now_local.date():
            today_total += amount
        if local_time.year == now_local.year and local_time.month == now_local.month:
            month_total += amount
    return {
        "merchant_name": merchant.merchant_name,
        "shop_name": merchant.shop_name,
        "total_orders": len(orders),
        "verified_payments": len(verified),
        "pending_payments": sum(v.verification_status in {"PENDING", "NOT_FOUND", "UNVERIFIED"} for v in verifications)
        + sum(order.order_status == "PENDING" for order in orders if not any(v.order_id == order.order_id for v in verifications)),
        "failed_payments": sum(v.verification_status == "PAYMENT_FAILED" for v in verifications),
        "unverified_claims": sum(v.verification_status in {"NOT_FOUND", "VERIFICATION_UNAVAILABLE", "REVIEW_REQUIRED"} for v in verifications),
        "suspicious_claims": sum(v.verification_status in {"AMOUNT_MISMATCH", "RECEIVER_MISMATCH", "DUPLICATE_REFERENCE", "REVIEW_REQUIRED"} for v in verifications),
        "total_verified_amount_paise": sum(v.amount_paise or 0 for v in verified),
        "fraud_alerts": db.query(MerchantAlert).filter_by(merchant_id=merchant.merchant_id, is_read=False).count(),
        "daily_summary": {"date": now_local.date().isoformat(), "verified_amount_paise": today_total},
        "monthly_summary": {"month": now_local.strftime("%Y-%m"), "verified_amount_paise": month_total},
        "recent_transactions": [_row(*pair) for pair in recent_pairs],
        "recent_alerts": [
            {"alert_id": a.alert_id, "order_id": a.order_id, "alert_type": a.alert_type, "severity": a.severity,
             "message": a.message, "is_read": a.is_read, "created_at": a.created_at.isoformat()}
            for a in recent_alerts
        ],
    }


@router.get("/transactions", response_model=TransactionsPage)
def transactions(
    q: str = Query(default=None, max_length=100),
    start_date: date = None,
    end_date: date = None,
    payment_status: str = Query(default=None, max_length=32),
    verification_status: str = Query(default=None, max_length=32),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    query = _filtered(_transaction_query(db, merchant.merchant_id), q, start_date, end_date, payment_status, verification_status)
    total = query.count()
    results = query.order_by(PaymentVerification.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [_row(*pair) for pair in results], "page": page, "page_size": page_size, "total": total}


@router.get("/transactions/export")
def export_transactions(
    q: str = Query(default=None, max_length=100),
    start_date: date = None,
    end_date: date = None,
    payment_status: str = None,
    verification_status: str = None,
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db),
):
    query = _filtered(_transaction_query(db, merchant.merchant_id), q, start_date, end_date, payment_status, verification_status)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[
        "order_id", "transaction_reference", "expected_amount_paise", "received_amount_paise",
        "payment_status", "verification_status", "risk_level", "date_time",
    ])
    writer.writeheader()
    for pair in query.order_by(PaymentVerification.created_at.desc()).all():
        row = _row(*pair)
        reference = row["transaction_reference"]
        if reference.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
            row["transaction_reference"] = "'" + reference
        writer.writerow(row)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=merchant-transactions.csv"})
