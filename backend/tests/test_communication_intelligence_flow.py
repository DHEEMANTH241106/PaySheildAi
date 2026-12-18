from database.tables import CommunicationFlag, User
from services.transaction.intelligence_adapter import IntelligenceAdapter


def test_communication_signal_persists_and_is_read_by_transaction_engine(api_context):
    client, session_factory = api_context
    db = session_factory()
    db.add(User(id=721, name="Test sender", role="user"))
    db.commit()
    db.close()

    response = client.post(
        "/api/communication/analyze",
        json={
            "message": (
                "Pay 100 processing fee to handoffcase721@upi immediately "
                "to claim your reward."
            )
        },
    )
    assert response.status_code == 200, response.text
    assert "handoffcase721@upi" in response.json()["extracted_upi_ids"]

    db = session_factory()
    try:
        stored = (
            db.query(CommunicationFlag)
            .filter_by(suspicious_upi_id="handoffcase721@upi")
            .one()
        )
        assert stored.evidence_status == "UNVERIFIED"
        intelligence = IntelligenceAdapter().get_fraud_intelligence(
            db, "handoffcase721@upi"
        )
        assert intelligence["unverified_reports"] == 1
        assert intelligence["validated_reports"] == 0
    finally:
        db.close()

    transaction = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-COMM-FLOW-721",
            "sender_id": "721",
            "receiver_upi_id": "handoffcase721@upi",
            "amount": 100,
            "currency": "INR",
            "transaction_type": "P2P",
            "timestamp": "2026-12-18T11:00:00+05:30",
            "payment_purpose": "personal",
        },
    )
    assert transaction.status_code == 200, transaction.text
    assert transaction.json()["details"]["intelligence_status"] == "AVAILABLE"
    assert not any("validated fraud signals" in reason for reason in transaction.json()["reasons"])
