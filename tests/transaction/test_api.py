import pytest
from fastapi.testclient import TestClient
from backend.main import app
from datetime import datetime

client = TestClient(app)

def test_health_check():
    response = client.get("/api/v1/transactions/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_assess_normal_transaction():
    payload = {
        "transaction_id": "TEST-001",
        "sender_id": "USER-001",
        "receiver_upi_id": "receiver001@demo",
        "amount": 500,
        "currency": "INR",
        "transaction_type": "P2P",
        "timestamp": datetime.now().isoformat(),
        "payment_purpose": "personal"
    }
    response = client.post("/api/v1/transactions/assess", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["transaction_id"] == "TEST-001"
    assert data["risk_level"] in ["LOW", "MEDIUM", "HIGH"]
    assert "risk_score" in data

def test_assess_high_amount_transaction():
    payload = {
        "transaction_id": "TEST-002",
        "sender_id": "USER-001",
        "receiver_upi_id": "receiver001@demo",
        "amount": 50000, # Significantly higher than default 500 avg
        "currency": "INR",
        "transaction_type": "P2P",
        "timestamp": datetime.now().isoformat(),
        "payment_purpose": "personal"
    }
    response = client.post("/api/v1/transactions/assess", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_score"] > 0
    assert any("amount" in reason.lower() for reason in data["reasons"])
