"""Merchant alerts and suspicious-activity reporting."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from merchant_protection.database import get_db
from merchant_protection.models import MerchantAlert, MerchantFraudReport, MerchantOrder, utc_now
from database.tables import CommunicationFlag
from merchant_protection.routes.common import current_merchant, owned_order
from merchant_protection.schemas import (
    AlertReadResult, AlertsPage, FraudReportRead, FraudReportRequest, RetryEventsRead,
)
from merchant_protection.services.alert_service import record_intelligence_event, retry_failed_events

router = APIRouter(prefix="/api/v1/merchant", tags=["Fraud alerts and reports"])


@router.get("/alerts", response_model=AlertsPage)
def list_alerts(unread_only: bool = False, page: int = Query(default=1, ge=1),
                page_size: int = Query(default=20, ge=1, le=100),
                merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    query = db.query(MerchantAlert).filter_by(merchant_id=merchant.merchant_id)
    if unread_only:
        query = query.filter_by(is_read=False)
    total = query.count()
    alerts = query.order_by(MerchantAlert.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [
        {"alert_id": a.alert_id, "order_id": a.order_id, "alert_type": a.alert_type,
         "severity": a.severity, "message": a.message, "is_read": a.is_read,
         "created_at": a.created_at.isoformat()} for a in alerts
    ], "page": page, "page_size": page_size, "total": total}


@router.patch("/alerts/{alert_id}/read", response_model=AlertReadResult)
def mark_alert_read(alert_id: str, merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    alert = db.query(MerchantAlert).filter_by(alert_id=alert_id, merchant_id=merchant.merchant_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    db.commit()
    return {"alert_id": alert.alert_id, "is_read": alert.is_read}


@router.post("/report-fraud", status_code=201, response_model=FraudReportRead)
def report_suspicious_activity(
    payload: FraudReportRequest,
    merchant=Depends(current_merchant),
    db: Session = Depends(get_db)
):
    if payload.order_id:
        owned_order(db, merchant.merchant_id, payload.order_id)

    report = MerchantFraudReport(
        report_id=str(uuid.uuid4()),
        merchant_id=merchant.merchant_id,
        order_id=payload.order_id,
        description=payload.description,
        reference=payload.transaction_reference,
    )
    db.add(report)

    if payload.suspicious_upi_id:
        flag = CommunicationFlag(
            id=None,
            message_text=payload.description,
            suspicious_upi_id=payload.suspicious_upi_id,
            suspicious_url=None,
            risk_score=50,
            risk_level="MEDIUM",
            evidence_status="REPORTED",
        )
        db.add(flag)

    record_intelligence_event(
        db,
        merchant.merchant_id,
        payload.order_id,
        "MERCHANT_REPORTED_ACTIVITY",
        "MEDIUM",
        "Merchant submitted suspicious activity for investigation.",
        f"report:{report.report_id}",
    )

    db.commit()

    return {
        "report_id": report.report_id,
        "review_status": report.review_status,
        "created_at": report.created_at.isoformat(),
    }

@router.post("/integration-events/retry", response_model=RetryEventsRead)
def retry_intelligence_events(merchant=Depends(current_merchant), db: Session = Depends(get_db)):
    result = retry_failed_events(db, merchant.merchant_id)
    db.commit()
    return result
