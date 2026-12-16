from datetime import timedelta

from app.database import Base
from app.models import FraudIntelligenceEvent, MerchantOrder, PaymentRecord, utc_now
from app.services import payment_service
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .conftest import create_order, current_test_db, register
from .test_payments import simulate, verify


def test_dashboard_filters_csv_reports_and_alert_read(client):
    _, headers = register(client)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"], "INCORRECT_AMOUNT")
    result = verify(client, headers, order["order_id"], payment["transaction_reference"]).json()
    assert result["verification_status"] == "AMOUNT_MISMATCH"
    history = client.get("/api/v1/merchant/transactions?verification_status=AMOUNT_MISMATCH", headers=headers)
    assert history.json()["total"] == 1
    csv_response = client.get("/api/v1/merchant/transactions/export", headers=headers)
    assert "transaction_reference" in csv_response.text
    alerts = client.get("/api/v1/merchant/alerts", headers=headers).json()["items"]
    assert alerts
    assert client.patch(f"/api/v1/merchant/alerts/{alerts[0]['alert_id']}/read", headers=headers).json()["is_read"]
    report = client.post("/api/v1/merchant/report-fraud", headers=headers, json={
        "description": "Suspicious payment message", "order_id": order["order_id"],
    })
    assert report.status_code == 201
    assert report.json()["review_status"] == "UNREVIEWED"


def test_verification_service_failure_fails_closed(client, monkeypatch):
    _, headers = register(client)
    order = create_order(client, headers)
    monkeypatch.setattr(payment_service, "get_trusted_payment", lambda *args: {"unavailable": True})
    result = verify(client, headers, order["order_id"], "SERVICE-DOWN")
    assert result.json()["verification_status"] == "VERIFICATION_UNAVAILABLE"
    assert result.json()["order_status"] == "PENDING"


def test_intelligence_failure_is_preserved_for_retry(client, monkeypatch):
    _, headers = register(client)
    monkeypatch.setattr("app.services.alert_service.submit_event", lambda event: False)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"], "INCORRECT_AMOUNT")
    verify(client, headers, order["order_id"], payment["transaction_reference"])
    db, generator = current_test_db()
    try:
        event = db.query(FraudIntelligenceEvent).filter_by(merchant_id=headers["X-Merchant-ID"]).first()
        assert event is not None
        assert event.submitted is False
        assert event.attempts == 1
    finally:
        generator.close()
    monkeypatch.setattr("app.services.alert_service.submit_event", lambda event: True)
    retry = client.post("/api/v1/merchant/integration-events/retry", headers=headers)
    assert retry.json() == {"attempted": 1, "submitted": 1}
    db, generator = current_test_db()
    try:
        event = db.query(FraudIntelligenceEvent).filter_by(merchant_id=headers["X-Merchant-ID"]).first()
        assert event.submitted is True
        assert event.attempts == 2
    finally:
        generator.close()


def test_late_payment_for_expired_order_is_recorded_for_review(client):
    _, headers = register(client)
    order_data = create_order(client, headers)
    db, generator = current_test_db()
    try:
        order = db.query(MerchantOrder).filter_by(order_id=order_data["order_id"]).first()
        order.expires_at = utc_now() - timedelta(minutes=5)
        db.add(PaymentRecord(
            payment_id="late-payment",
            transaction_reference="LATE-TXN-1",
            order_id=order.order_id,
            merchant_id=order.merchant_id,
            sender_id="demo-customer-01",
            receiver_upi_id=order.receiver_upi_id,
            amount_paise=order.expected_amount_paise,
            currency="INR",
            payment_status="SUCCESS",
            source="SIMULATED_PAYMENT_RECORD",
        ))
        db.commit()
    finally:
        generator.close()
    order = client.get(f"/api/v1/merchant/orders/{order_data['order_id']}", headers=headers).json()
    assert order["order_status"] == "EXPIRED"
    result = verify(client, headers, order_data["order_id"], "LATE-TXN-1")
    assert result.json()["verification_status"] == "ORDER_EXPIRED"
    assert result.json()["order_status"] == "EXPIRED"

    cancelled_data = create_order(client, headers)
    assert client.patch(
        f"/api/v1/merchant/orders/{cancelled_data['order_id']}/cancel", headers=headers
    ).status_code == 200
    db, generator = current_test_db()
    try:
        cancelled_order = db.query(MerchantOrder).filter_by(order_id=cancelled_data["order_id"]).first()
        db.add(PaymentRecord(
            payment_id="late-cancelled-payment",
            transaction_reference="LATE-TXN-CANCELLED",
            order_id=cancelled_order.order_id,
            merchant_id=cancelled_order.merchant_id,
            sender_id="demo-customer-02",
            receiver_upi_id=cancelled_order.receiver_upi_id,
            amount_paise=cancelled_order.expected_amount_paise,
            currency="INR",
            payment_status="SUCCESS",
            source="SIMULATED_PAYMENT_RECORD",
        ))
        db.commit()
    finally:
        generator.close()
    cancelled_result = verify(client, headers, cancelled_data["order_id"], "LATE-TXN-CANCELLED")
    assert cancelled_result.json()["verification_status"] == "REVIEW_REQUIRED"
    assert cancelled_result.json()["order_status"] == "CANCELLED"


def test_database_records_persist_across_api_requests(client):
    profile, headers = register(client)
    order = create_order(client, headers)
    fetched = client.get(f"/api/v1/merchant/orders/{order['order_id']}", headers=headers)
    assert fetched.status_code == 200
    assert client.get("/api/v1/merchant/profile", headers=headers).json()["merchant_id"] == profile["merchant_id"]


def test_success_payment_filter_and_csv_formula_protection(client):
    _, headers = register(client)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"], "SUCCESS", "=CMD()")
    assert verify(client, headers, order["order_id"], payment["transaction_reference"]).json()["verification_status"] == "VERIFIED"
    filtered = client.get("/api/v1/merchant/transactions?payment_status=SUCCESS", headers=headers)
    assert filtered.json()["total"] == 1
    exported = client.get("/api/v1/merchant/transactions/export", headers=headers)
    assert "'=CMD()" in exported.text


def test_database_file_persists_across_engine_reopen():
    database_path = "tests\\persistence-check.db"
    url = f"sqlite:///{database_path}"
    first_engine = create_engine(url, future=True)
    Base.metadata.create_all(first_engine)
    Session = sessionmaker(bind=first_engine, future=True)
    db = Session()
    from app.models import Merchant
    db.add(Merchant(
        merchant_id="persisted-test-merchant",
        user_id="persisted-test-user",
        merchant_name="Persisted Owner",
        shop_name="Persisted Shop",
        email="persisted@example.test",
        phone_number="+919876543210",
        registered_upi_id="persisted@demo.upi",
    ))
    db.commit()
    db.close()
    first_engine.dispose()
    second_engine = create_engine(url, future=True)
    Session = sessionmaker(bind=second_engine, future=True)
    db = Session()
    try:
        assert db.query(Merchant).filter_by(merchant_id="persisted-test-merchant").one()
    finally:
        db.close()
        second_engine.dispose()
        import os
        os.remove(database_path)
