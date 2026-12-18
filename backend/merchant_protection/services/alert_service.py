"""Helpers for deduplicated merchant-facing alerts and intelligence events."""
import json
import uuid

from merchant_protection.integrations.fraud_intelligence_service import submit_event
from merchant_protection.models import FraudIntelligenceEvent, MerchantAlert, utc_now


def create_alert(db, merchant_id, order_id, alert_type, severity, message, key):
    existing = db.query(MerchantAlert).filter_by(deduplication_key=key).first()
    if existing:
        return existing
    alert = MerchantAlert(
        alert_id=str(uuid.uuid4()),
        merchant_id=merchant_id,
        order_id=order_id,
        alert_type=alert_type,
        severity=severity,
        message=message,
        deduplication_key=key,
    )
    db.add(alert)
    db.flush()
    return alert


def record_intelligence_event(db, merchant_id, order_id, event_type, severity, description, key):
    existing = (
        db.query(FraudIntelligenceEvent)
        .filter_by(deduplication_key=key)
        .first()
    )
    if existing:
        return existing
    event = FraudIntelligenceEvent(
        event_id=str(uuid.uuid4()),
        merchant_id=merchant_id,
        order_id=order_id,
        event_type=event_type,
        severity=severity,
        description=description,
        deduplication_key=key,
    )
    db.add(event)
    db.flush()
    event_payload = {
        "event_id": event.event_id,
        "source_module": "MERCHANT_PROTECTION",
        "merchant_id": merchant_id,
        "order_id": order_id,
        "event_type": event_type,
        "severity": severity,
        "review_status": "UNREVIEWED",
        "description": description,
        "created_at": utc_now().isoformat(),
    }
    event.attempts = 1
    event.submitted = submit_event(event_payload)
    return event


def retry_failed_events(db, merchant_id):
    events = (
        db.query(FraudIntelligenceEvent)
        .filter_by(merchant_id=merchant_id, submitted=False)
        .order_by(FraudIntelligenceEvent.created_at.asc())
        .limit(50)
        .all()
    )
    for event in events:
        event.attempts += 1
        event.submitted = submit_event({
            "event_id": event.event_id,
            "source_module": "MERCHANT_PROTECTION",
            "merchant_id": event.merchant_id,
            "order_id": event.order_id,
            "event_type": event.event_type,
            "severity": event.severity,
            "review_status": event.review_status,
            "description": event.description,
            "created_at": event.created_at.isoformat(),
        })
    return {"attempted": len(events), "submitted": sum(event.submitted for event in events)}
