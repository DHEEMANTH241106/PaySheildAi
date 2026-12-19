"""Regression tests for Issue 1 (Transaction Risk), Issue 2 (Screenshot Fraud), and Issue 3 (QR Lifecycle)."""
import csv
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from database.tables import CommunicationFlag, Transaction, User
from merchant_protection.models import PaymentRecord, QrPaymentSession


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_upi_sender_history_and_evidence_based_breakdown(api_context):
    client, session_factory = api_context
    db = session_factory()
    now = datetime.now(timezone.utc)

    # Seed established genuine sender with UPI ID
    user = User(
        name="Business Owner",
        email="business-owner@example.test",
        upi_id="business-owner@upi",
        role="user",
    )
    db.add(user)
    db.flush()
    for i in range(5):
        db.add(
            Transaction(
                transaction_ref=f"BIZ-SEED-{i}",
                sender_id=user.id,
                receiver_upi_id="supplier-demo@upi",
                amount=50000.0,
                transaction_type="P2M",
                transaction_status="SUCCESS",
                created_at=now - timedelta(hours=(i + 1) * 6),
            )
        )

    # Seed validated fraud receiver for CRITICAL test
    for idx in range(2):
        db.add(
            CommunicationFlag(
                suspicious_upi_id="confirmed-fraud@upi",
                analysis_id=f"COMM-VALID-{idx}",
                indicator_key=f"KEY-VALID-{idx}",
                risk_score=95.0,
                risk_level="HIGH",
                evidence_status="VALIDATED",
            )
        )
    db.commit()
    db.close()

    # 1. Legitimate established high-value merchant payment -> LOW, AVAILABLE history, 0 sender/receiver risk
    genuine = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-ISSUE1-LOW",
            "sender_id": "business-owner@upi",
            "receiver_upi_id": "supplier-demo@upi",
            "amount": 50000,
            "currency": "INR",
            "transaction_type": "P2M",
            "timestamp": "2026-12-19T12:00:00+05:30",
        },
    )
    assert genuine.status_code == 200, genuine.text
    genuine_data = genuine.json()
    assert genuine_data["risk_level"] == "LOW"
    assert genuine_data["details"]["history_availability"] == "AVAILABLE"
    assert genuine_data["details"]["new_beneficiary"] is False
    assert genuine_data["details"]["sender_risk_score"] == 0.0
    assert genuine_data["details"]["receiver_risk_score"] == 0.0

    # 2. Validated fraud receiver -> CRITICAL, receiver_risk_score > sender_risk_score (not hardcoded 40/60)
    fraud = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-ISSUE1-CRIT",
            "sender_id": "known-victim@upi",
            "receiver_upi_id": "confirmed-fraud@upi",
            "amount": 50,
            "currency": "INR",
            "transaction_type": "P2P",
            "timestamp": "2026-12-19T12:00:00+05:30",
        },
    )
    assert fraud.status_code == 200, fraud.text
    fraud_data = fraud.json()
    assert fraud_data["risk_level"] == "CRITICAL"
    assert fraud_data["risk_score"] >= 85
    assert fraud_data["details"]["receiver_risk_score"] == float(fraud_data["risk_score"])
    assert fraud_data["details"]["sender_risk_score"] == 0.0


def test_seven_synthetic_screenshots_separate_tampering_and_verification_risk(api_context):
    client, session_factory = api_context
    reg = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "ss-regression-merchant",
            "merchant_name": "Demo Merchant",
            "shop_name": "Demo Shop",
            "email": "ss-reg@example.test",
            "phone_number": "+919000000099",
            "registered_upi_id": "demo-merchant@upi",
        },
    )
    assert reg.status_code == 201, reg.text
    merchant_id = reg.json()["merchant_id"]
    headers = {"X-Merchant-ID": merchant_id}

    db = session_factory()
    ts_utc = datetime(2026, 12, 19, 10, 0, 0, tzinfo=timezone.utc)
    past = datetime.now(timezone.utc) - timedelta(minutes=15)
    db.add(
        PaymentRecord(
            payment_id=str(uuid.uuid4()),
            transaction_reference="DEMO202612190001",
            merchant_id=merchant_id,
            receiver_upi_id="demo-merchant@upi",
            amount_paise=10000,
            currency="INR",
            payment_status="SUCCESS",
            payment_timestamp=ts_utc,
            created_at=past,
        )
    )
    db.add(
        PaymentRecord(
            payment_id=str(uuid.uuid4()),
            transaction_reference="DEMO202612190777",
            merchant_id=merchant_id,
            receiver_upi_id="demo-merchant@upi",
            amount_paise=10000,
            currency="INR",
            payment_status="FAILED",
            payment_timestamp=ts_utc,
            created_at=past,
        )
    )
    db.commit()
    db.close()

    ss_dir = BACKEND_DIR / "datasets" / "synthetic_screenshots"
    expected_statuses = {
        "synthetic_consistent_demo": ("MATCHED_TO_RECORD", "LOW"),
        "amount_manipulated": ("MISMATCH", "HIGH"),
        "receiver_manipulated": ("MISMATCH", "HIGH"),
        "reference_manipulated": ("NOT_FOUND", "MEDIUM"),
        "fake_reference": ("NOT_FOUND", "MEDIUM"),
        "failed_payment": ("FAILED", "HIGH"),
        "duplicate_reference": ("DUPLICATE_REFERENCE", "HIGH"),
    }

    with (ss_dir / "manifest.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            scenario = row["scenario"]
            with (ss_dir / row["filename"]).open("rb") as img_f:
                resp = client.post(
                    "/api/v1/merchant/verify-screenshot",
                    headers=headers,
                    files={"file": (row["filename"], img_f.read(), "image/png")},
                )
            assert resp.status_code == 200, resp.text
            data = resp.json()
            exp_status, exp_risk = expected_statuses[scenario]
            assert data["verification_status"] == exp_status, f"{scenario}: {data}"
            assert data["risk_level"] == exp_risk, f"{scenario}: {data}"
            assert data["payment_confirmation_status"] == "UNAVAILABLE"
            assert "payment_verification_risk" in data
            assert "image_tampering_risk" in data
            assert data["verification_status"] != "VERIFIED"


def test_qr_session_ignores_prior_payments_and_handles_ist_countdown_and_expiry(api_context):
    client, session_factory = api_context
    reg = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "qr-regression-merchant",
            "merchant_name": "QR Regression",
            "shop_name": "QR Shop",
            "email": "qr-reg@example.test",
            "phone_number": "+919000000088",
            "registered_upi_id": "qr-reg@upi",
        },
    )
    assert reg.status_code == 201, reg.text
    merchant_id = reg.json()["merchant_id"]
    headers = {"X-Merchant-ID": merchant_id}

    # Seed an older SUCCESS payment with the same amount (10000 paise)
    db = session_factory()
    past = datetime.now(timezone.utc) - timedelta(minutes=10)
    db.add(
        PaymentRecord(
            payment_id=str(uuid.uuid4()),
            transaction_reference="OLD-PAY-10000",
            merchant_id=merchant_id,
            receiver_upi_id="qr-reg@upi",
            amount_paise=10000,
            currency="INR",
            payment_status="SUCCESS",
            payment_timestamp=past,
            created_at=past,
        )
    )
    db.commit()
    db.close()

    # Creating a 10-minute QR without reference must remain PENDING (~600s remaining in IST)
    created = client.post(
        "/api/v1/merchant/qr-sessions",
        headers=headers,
        json={
            "merchant_upi_id": "qr-reg@upi",
            "amount_paise": 10000,
            "validity_minutes": 10,
            "currency": "INR",
        },
    )
    assert created.status_code == 201, created.text
    qr = created.json()
    assert qr["payment_status"] == "PENDING"

    ist = ZoneInfo("Asia/Kolkata")
    expires_ist = datetime.fromisoformat(qr["expires_at"].replace("Z", "+00:00")).astimezone(ist)
    remaining = (expires_ist - datetime.now(ist)).total_seconds()
    assert 590 <= remaining <= 605

    # Simulate expiry in DB and verify GET returns EXPIRED
    db = session_factory()
    row = db.query(QrPaymentSession).filter_by(session_id=qr["session_id"]).one()
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db.commit()
    db.close()

    expired = client.get(f"/api/v1/merchant/qr-sessions/{qr['session_id']}", headers=headers)
    assert expired.status_code == 200
    assert expired.json()["payment_status"] == "EXPIRED"

    # Create a 10-minute QR and verify via payment notification extraction
    qr_notif = client.post(
        "/api/v1/merchant/qr-sessions",
        headers=headers,
        json={
            "merchant_upi_id": "qr-reg@upi",
            "amount_paise": 25000,
            "validity_minutes": 10,
            "currency": "INR",
        },
    ).json()
    assert qr_notif["payment_status"] == "PENDING"

    # Mismatched amount notification should fail with 422
    bad_notif = client.post(
        f"/api/v1/merchant/qr-sessions/{qr_notif['session_id']}/verify-notification",
        headers=headers,
        json={"notification_text": "Received Rs.100.00 from user@upi. UPI Ref: 435218901234"},
    )
    assert bad_notif.status_code == 422

    # Matching notification should mark SUCCESS and expire/invalidate the QR immediately
    ok_notif = client.post(
        f"/api/v1/merchant/qr-sessions/{qr_notif['session_id']}/verify-notification",
        headers=headers,
        json={"notification_text": "Received Rs.250.00 from user@upi. UPI Ref: 435218901234"},
    )
    assert ok_notif.status_code == 200, ok_notif.text
    ok_data = ok_notif.json()
    assert ok_data["payment_status"] == "SUCCESS"
    assert ok_data["verification_status"] == "VERIFIED_BY_NOTIFICATION"
    assert ok_data["transaction_id"] == "435218901234"
    expires_after = datetime.fromisoformat(ok_data["expires_at"].replace("Z", "+00:00"))
    assert expires_after <= datetime.now(timezone.utc) + timedelta(seconds=1)

