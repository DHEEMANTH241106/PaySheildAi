import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from api.transaction import assessment_service
from database.connection import Base, initialize_database
from database.tables import CommunicationFlag, User
from services.fraud_intelligence import FraudIntelligenceService
from services.transaction.intelligence_adapter import IntelligenceAdapter


def test_communication_signal_persists_and_affects_transaction_assessment(
    api_context, monkeypatch
):
    client, session_factory = api_context
    monkeypatch.setattr(
        assessment_service.model_service,
        "predict",
        lambda _features: None,
    )

    db = session_factory()
    db.add(User(id=721, name="Test sender", role="user"))
    db.commit()
    db.close()

    transaction_payload = {
        "transaction_id": "TXN-COMM-FLOW-721",
        "sender_id": "721",
        "receiver_upi_id": "handoffcase721@upi",
        "amount": 100,
        "currency": "INR",
        "transaction_type": "P2P",
        "timestamp": "2026-12-18T11:00:00+05:30",
        "payment_purpose": "personal",
    }
    baseline = client.post(
        "/api/v1/transactions/assess",
        json=transaction_payload,
    )
    assert baseline.status_code == 200, baseline.text
    baseline_score = baseline.json()["risk_score"]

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
    communication_result = response.json()
    assert "handoffcase721@upi" in communication_result["extracted_upi_ids"]
    assert communication_result["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"

    db = session_factory()
    try:
        stored = (
            db.query(CommunicationFlag)
            .filter_by(suspicious_upi_id="handoffcase721@upi")
            .one()
        )
        assert stored.evidence_status == "UNVERIFIED"
        assert stored.analysis_id == communication_result["analysis_id"]
        assert stored.indicator_key
        intelligence = IntelligenceAdapter().get_fraud_intelligence(
            db, "handoffcase721@upi"
        )
        assert intelligence["unverified_reports"] == 1
        assert intelligence["validated_reports"] == 0
        assert intelligence["signals"][0]["analysis_id"] == communication_result["analysis_id"]

        duplicate = CommunicationFlag(
            suspicious_upi_id="handoffcase721@upi",
            analysis_id=communication_result["analysis_id"],
            indicator_key=stored.indicator_key,
            risk_score=stored.risk_score,
            risk_level=stored.risk_level,
            evidence_status="UNVERIFIED",
        )
        db.add(duplicate)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        unverified_assessment = client.post(
            "/api/v1/transactions/assess",
            json={
                **transaction_payload,
                "transaction_id": "TXN-COMM-UNVERIFIED-721",
            },
        )
        assert unverified_assessment.status_code == 200, unverified_assessment.text
        assert unverified_assessment.json()["risk_score"] == baseline_score

        # Simulate the evidence review transition before testing report-based scoring.
        stored.evidence_status = "REPORTED"
        db.commit()
    finally:
        db.close()

    transaction = client.post(
        "/api/v1/transactions/assess",
        json={
            **transaction_payload,
            "transaction_id": "TXN-COMM-REPORTED-721",
        },
    )
    assert transaction.status_code == 200, transaction.text
    transaction_result = transaction.json()
    assert transaction_result["details"]["intelligence_status"] == "AVAILABLE"
    assert transaction_result["risk_score"] == baseline_score + 20
    assert (
        "Communication module found 1 unvalidated suspicious reports"
        in transaction_result["reasons"]
    )


def test_fraud_intelligence_service_deduplicates_indicators_per_analysis(api_context):
    _, session_factory = api_context
    service = FraudIntelligenceService(session_factory=session_factory)

    result = service.submit_indicators(
        upi_ids=[" DuplicateCase@UPI ", "duplicatecase@upi"],
        urls=["https://example.test/fraud", "https://example.test/fraud"],
        risk_level="MEDIUM",
        risk_score=45,
        analysis_id="COMM-DUPLICATE-TEST",
    )
    assert result == "INDICATOR_SUBMITTED"

    db = session_factory()
    try:
        flags = (
            db.query(CommunicationFlag)
            .filter_by(analysis_id="COMM-DUPLICATE-TEST")
            .all()
        )
        assert len(flags) == 2
        assert {flag.suspicious_upi_id for flag in flags if flag.suspicious_upi_id} == {
            "duplicatecase@upi"
        }
        assert {flag.suspicious_url for flag in flags if flag.suspicious_url} == {
            "https://example.test/fraud"
        }
    finally:
        db.close()


def test_database_initialization_migrates_existing_communication_flags():
    legacy_engine = create_engine("sqlite://")
    try:
        with legacy_engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE communication_flags "
                    "(id INTEGER PRIMARY KEY, suspicious_upi_id VARCHAR(150))"
                )
            )

        initialize_database(legacy_engine)

        columns = {
            column["name"]
            for column in inspect(legacy_engine).get_columns("communication_flags")
        }
        indexes = {
            index["name"]
            for index in inspect(legacy_engine).get_indexes("communication_flags")
        }
        assert {"analysis_id", "indicator_key"} <= columns
        assert "uq_communication_flags_analysis_indicator" in indexes
    finally:
        legacy_engine.dispose()
