from database.tables import CommunicationFlag, User


def test_reported_signal_is_visible_but_cannot_be_promoted_to_high_by_ml_alone(api_context):
    client, session_factory = api_context
    db = session_factory()
    db.add(User(id=722, name="Test sender", role="user"))
    db.add(
        CommunicationFlag(
            suspicious_upi_id="reportedcase722@upi",
            risk_score=50,
            risk_level="MEDIUM",
            evidence_status="REPORTED",
        )
    )
    db.commit()
    db.close()

    response = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-REPORTED-FLOW-722",
            "sender_id": "722",
            "receiver_upi_id": "reportedcase722@upi",
            "amount": 100,
            "currency": "INR",
            "transaction_type": "P2P",
            "timestamp": "2026-12-18T11:00:00+05:30",
            "payment_purpose": "personal",
        },
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["risk_score"] <= 59
    assert result["risk_level"] != "HIGH"
    assert not any(
        "unvalidated suspicious reports" in reason.lower()
        for reason in result["reasons"]
    )

    db = session_factory()
    try:
        stored = db.query(CommunicationFlag).filter_by(
            suspicious_upi_id="reportedcase722@upi"
        ).one()
        assert stored.evidence_status == "REPORTED"
    finally:
        db.close()
