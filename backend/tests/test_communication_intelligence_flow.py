import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from api.transaction import assessment_service
from database.connection import Base, initialize_database
from database.tables import CommunicationFlag, ReceiverRiskProfile, User
from services.fraud_intelligence import FraudIntelligenceService
from services.transaction.intelligence_adapter import IntelligenceAdapter
from services.transaction.sender_profile import ReceiverProfileService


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

    def assess(transaction_id):
        response = client.post(
            "/api/v1/transactions/assess",
            json={**transaction_payload, "transaction_id": transaction_id},
        )
        assert response.status_code == 200, response.text
        return response.json()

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

        receiver_risk = ReceiverProfileService().get_receiver_risk(
            db, "handoffcase721@upi"
        )
        assert receiver_risk["reputation_status"] == "SUSPICIOUS"
        assert receiver_risk["unverified_reports"] == 1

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

        unverified_assessment = assess(
            "TXN-COMM-UNVERIFIED-721"
        )
        assert unverified_assessment["risk_score"] == baseline_score
        assert (
            unverified_assessment["details"]["intelligence_indicators"][0]["evidence_status"]
            == "UNVERIFIED"
        )

        # A report remains pending evidence and receives no direct rule-score points.
        stored.evidence_status = "REPORTED"
        db.commit()
        reported_intelligence = IntelligenceAdapter().get_fraud_intelligence(
            db, "handoffcase721@upi"
        )
        reported_profile = ReceiverProfileService().get_receiver_risk(
            db, "handoffcase721@upi"
        )
        assert reported_intelligence["reported_reports"] == 0
        assert reported_intelligence["unverified_reports"] == 1
        assert reported_profile["unverified_reports"] == 1
        assert reported_profile["reputation_status"] == "SUSPICIOUS"

        reported_assessment = assess("TXN-COMM-REPORTED-721")
        assert reported_assessment["risk_score"] == baseline_score
        assert not any(
            "unvalidated suspicious reports" in reason.lower()
            for reason in reported_assessment["reasons"]
        )

        stored.evidence_status = "VALIDATED"
        db.commit()
        validated_profile = ReceiverProfileService().get_receiver_risk(
            db, "handoffcase721@upi"
        )
        assert validated_profile["validated_reports"] == 1
        assert validated_profile["reputation_status"] == "CONFIRMED_FRAUD_SIGNAL"

        validated_assessment = assess("TXN-COMM-VALIDATED-721")
        assert validated_assessment["risk_score"] == baseline_score + 60
        assert (
            "Communication module found 1 validated fraud signals"
            in validated_assessment["reasons"]
        )

        stored.evidence_status = "REJECTED"
        db.commit()
        rejected_profile = ReceiverProfileService().get_receiver_risk(
            db, "handoffcase721@upi"
        )
        assert rejected_profile["fraud_report_count"] == 0
        assert rejected_profile["reputation_status"] == "NO_KNOWN_ADVERSE_EVIDENCE"

        rejected_assessment = assess("TXN-COMM-REJECTED-721")
        assert rejected_assessment["risk_score"] == baseline_score
        assert not any(
            "validated fraud signals" in reason.lower()
            for reason in rejected_assessment["reasons"]
        )
    finally:
        db.close()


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


def test_repeated_upi_across_analyses_counts_once(api_context):
    _, session_factory = api_context
    service = FraudIntelligenceService(session_factory=session_factory)

    for analysis_id in ("COMM-REPEAT-ONE", "COMM-REPEAT-TWO"):
        assert service.submit_indicators(
            upi_ids=["repeatcase@upi"],
            urls=[],
            risk_level="MEDIUM",
            risk_score=45,
            analysis_id=analysis_id,
        ) == "INDICATOR_SUBMITTED"

    db = session_factory()
    try:
        rows = (
            db.query(CommunicationFlag)
            .filter(CommunicationFlag.suspicious_upi_id == "repeatcase@upi")
            .all()
        )
        assert {row.analysis_id for row in rows} == {
            "COMM-REPEAT-ONE",
            "COMM-REPEAT-TWO",
        }

        intelligence = service.get_fraud_intelligence(db, "repeatcase@upi")
        reputation = service.lookup_upi_reputation("repeatcase@upi")
        assert intelligence["unverified_reports"] == 1
        assert len(intelligence["signals"]) == 1
        assert reputation["unverified_reports"] == 1
    finally:
        db.close()


def test_legacy_receiver_profile_uses_shared_evidence_status_counts(api_context):
    _, session_factory = api_context
    db = session_factory()
    db.add(
        ReceiverRiskProfile(
            receiver_upi_id="profilecase@upi",
            total_reports=3,
            validated_reports=1,
        )
    )
    db.commit()
    try:
        intelligence = FraudIntelligenceService().get_fraud_intelligence(
            db, "profilecase@upi"
        )
        receiver_risk = ReceiverProfileService().get_receiver_risk(
            db, "profilecase@upi"
        )
        assert intelligence["validated_reports"] == 1
        assert intelligence["unverified_reports"] == 2
        assert receiver_risk["validated_reports"] == 1
        assert receiver_risk["unverified_reports"] == 2
        assert receiver_risk["reputation_status"] == "CONFIRMED_FRAUD_SIGNAL"
    finally:
        db.close()


def test_concurrent_duplicate_submissions_are_idempotent(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from sqlalchemy.orm import sessionmaker

    engine = create_engine(
        f"sqlite:///{tmp_path / 'concurrent-intelligence.sqlite'}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    start_barrier = Barrier(5)

    def synchronized_session_factory():
        db = session_factory()
        start_barrier.wait(timeout=10)
        return db

    service = FraudIntelligenceService(
        session_factory=synchronized_session_factory
    )

    def submit_indicator(_):
        return service.submit_indicators(
            upi_ids=["concurrent@upi"],
            urls=[],
            risk_level="MEDIUM",
            risk_score=45,
            analysis_id="COMM-CONCURRENT-ONE",
        )

    try:
        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(submit_indicator, range(5)))
        assert results == ["INDICATOR_SUBMITTED"] * 5

        db = session_factory()
        try:
            assert (
                db.query(CommunicationFlag)
                .filter_by(
                    analysis_id="COMM-CONCURRENT-ONE",
                    suspicious_upi_id="concurrent@upi",
                )
                .count()
                == 1
            )
        finally:
            db.close()
    finally:
        engine.dispose()


def test_database_unavailability_is_reported_by_intelligence_service():
    from sqlalchemy.orm import sessionmaker

    unavailable_engine = create_engine("sqlite://")
    unavailable_service = FraudIntelligenceService(
        session_factory=sessionmaker(bind=unavailable_engine)
    )
    try:
        assert (
            unavailable_service.lookup_upi_reputation("missing@upi")["status"]
            == "UNAVAILABLE"
        )
        assert unavailable_service.submit_indicators(
            upi_ids=["missing@upi"],
            urls=[],
            risk_level="MEDIUM",
            risk_score=40,
            analysis_id="COMM-DB-UNAVAILABLE",
        ) == "SHARED_DB_UNAVAILABLE"
    finally:
        unavailable_engine.dispose()


def test_receiver_verification_reports_unavailable_without_raising():
    assert IntelligenceAdapter().get_receiver_verification("receiver@upi") == {
        "status": "UNAVAILABLE",
        "verified": False,
    }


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
