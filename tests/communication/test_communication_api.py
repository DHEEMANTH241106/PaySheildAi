from fastapi.testclient import TestClient

from backend.main import app
from backend.api import communication as comm_api

client = TestClient(app)


def test_communication_health_check():
    response = client.get("/api/communication/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["module"] == "communication_detection"
    assert data["model_loaded"] is True


def test_normal_conversation_safe_low():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Hi, I have sent you ₹500. Please check your account."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message_status"] == "SAFE"
    assert data["risk_level"] == "LOW"
    assert data["risk_score"] <= 29


def test_fake_cashback_suspicious_with_upfront_payment():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Congratulations! You won ₹10,000 cashback. Pay ₹100 to claim your reward."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message_status"] == "SUSPICIOUS"
    assert data["risk_level"] in ("MEDIUM", "HIGH")
    assert any("upfront" in r.lower() or "fee" in r.lower() or "payment" in r.lower() for r in data["risk_reasons"])


def test_fake_kyc_suspicious_impersonation_urgency():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Your bank account will be blocked today. Update your KYC immediately using this link."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message_status"] == "SUSPICIOUS"
    assert any("impersonation" in r.lower() or "urgent" in r.lower() or "kyc" in r.lower() for r in data["risk_reasons"])


def test_prize_payment_extracts_upi_and_flags_context():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Send ₹2,000 to reward123@upi to receive your prize."},
    )
    assert response.status_code == 200
    data = response.json()
    assert "reward123@upi" in data["extracted_upi_ids"]
    assert data["message_status"] == "SUSPICIOUS"


def test_suspicious_url_extracted_and_reported():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Click https://fake-bank-example.com to verify your bank account."},
    )
    assert response.status_code == 200
    data = response.json()
    assert "https://fake-bank-example.com" in data["extracted_urls"]
    assert data["message_status"] == "SUSPICIOUS"
    assert any("url" in r.lower() for r in data["risk_reasons"])


def test_normal_bill_reminder_safe_low():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Your electricity bill payment is due tomorrow."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message_status"] == "SAFE"
    assert data["risk_level"] == "LOW"


def test_legitimate_cashback_promotion_no_false_positive():
    response = client.post(
        "/api/communication/analyze",
        json={
            "message": "Get 5% cashback up to ₹100 on your next grocery order above ₹500 in the official app. No coupon needed."
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message_status"] == "SAFE"
    assert data["risk_level"] == "LOW"


def test_benign_message_with_upi_id_not_high_risk():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "Can you send me ₹250 for the cab split? My UPI is rahul@okaxis."},
    )
    assert response.status_code == 200
    data = response.json()
    assert "rahul@okaxis" in data["extracted_upi_ids"]
    assert data["risk_level"] == "LOW"


def test_unicode_and_currency_symbols():
    response = client.post(
        "/api/communication/analyze",
        json={"message": "नमस्ते, मैंने आपको ₹1,500 भेजे हैं। कृपया चेक करें।"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] in ("LOW", "MEDIUM", "HIGH")


def test_empty_and_whitespace_messages_rejected():
    for bad_msg in ("", "   \n\t  "):
        response = client.post("/api/communication/analyze", json={"message": bad_msg})
        assert response.status_code == 422


def test_oversized_message_rejected():
    response = client.post("/api/communication/analyze", json={"message": "a" * 5001})
    assert response.status_code == 422


def test_invalid_payload_rejected():
    response = client.post("/api/communication/analyze", json={"wrong_field": "hello"})
    assert response.status_code == 422


def test_unexpected_engine_error_returns_500(monkeypatch):
    def _boom(_msg):
        raise RuntimeError("Unexpected failure")

    monkeypatch.setattr(comm_api.analysis_engine, "analyze_message", _boom)
    response = client.post("/api/communication/analyze", json={"message": "Hello world"})
    assert response.status_code == 500
    assert response.json()["detail"] == "Internal server error"
