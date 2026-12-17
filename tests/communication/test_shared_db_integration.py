from datetime import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database.connection import Base
from backend.database.tables import CommunicationFlag, ReceiverRiskProfile
from backend.services.communication.analysis_engine import CommunicationAnalysisEngine
from backend.services.communication.intelligence_adapter import (
    SharedDBCommunicationIntelligenceAdapter,
)
from backend.services.transaction.assessment import RiskAssessmentService
from backend.services.transaction.sender_profile import (
    ReceiverProfileService,
    SenderProfileService,
)


@pytest.fixture
def temp_db_session_factory(tmp_path):
    db_file = tmp_path / "test_payshield.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    try:
        yield TestingSessionLocal
    finally:
        engine.dispose()


def _assess_transaction(receiver_upi_id: str, intel: dict) -> dict:
    sender_profile = SenderProfileService().get_sender_profile("USER-SHARED-001")
    receiver_risk = ReceiverProfileService().get_receiver_risk(receiver_upi_id)
    tx_data = {
        "transaction_id": "TXN-SHARED-001",
        "sender_id": "USER-SHARED-001",
        "receiver_upi_id": receiver_upi_id,
        "amount": 500.0,
        "currency": "INR",
        "transaction_type": "P2P",
        "timestamp": datetime.now().isoformat(),
        "payment_purpose": "personal",
    }
    return RiskAssessmentService().assess(sender_profile, receiver_risk, intel, tx_data)


def test_shared_db_upi_and_url_persistence_and_multiple_indicators(temp_db_session_factory):
    adapter = SharedDBCommunicationIntelligenceAdapter(session_factory=temp_db_session_factory)
    engine = CommunicationAnalysisEngine(intelligence_adapter=adapter)

    msg = (
        "Congratulations! You won ₹5,000 cashback. Pay ₹100 processing fee to "
        "Reward123@UPI or backup99@ybl. Click https://fake-cashback-example.com to claim."
    )
    result = engine.analyze_message(msg)

    assert result["analysis_id"].startswith("COMM-")
    assert result["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"
    assert set(result["extracted_upi_ids"]) == {"Reward123@UPI", "backup99@ybl"}
    assert result["extracted_urls"] == ["https://fake-cashback-example.com"]

    with temp_db_session_factory() as session:
        rows = session.query(CommunicationFlag).all()
        upis = {r.suspicious_upi_id for r in rows if r.suspicious_upi_id}
        urls = {r.suspicious_url for r in rows if r.suspicious_url}
        statuses = {r.evidence_status for r in rows}

        assert upis == {"reward123@upi", "backup99@ybl"}
        assert urls == {"https://fake-cashback-example.com"}
        assert statuses == {"UNVERIFIED"}


def test_shared_db_duplicate_submission_does_not_create_duplicates(temp_db_session_factory):
    adapter = SharedDBCommunicationIntelligenceAdapter(session_factory=temp_db_session_factory)
    engine = CommunicationAnalysisEngine(intelligence_adapter=adapter)

    msg = "Pay ₹100 processing fee to dup123@upi at https://fake-bank-example.com."
    res1 = engine.analyze_message(msg)
    res2 = engine.analyze_message(msg)

    assert res1["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"
    assert res2["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"

    with temp_db_session_factory() as session:
        upi_rows = (
            session.query(CommunicationFlag)
            .filter(CommunicationFlag.suspicious_upi_id == "dup123@upi")
            .all()
        )
        url_rows = (
            session.query(CommunicationFlag)
            .filter(CommunicationFlag.suspicious_url == "https://fake-bank-example.com")
            .all()
        )
        assert len(upi_rows) == 1
        assert len(url_rows) == 1


def test_shared_db_lifecycle_preservation_and_karthik_retrieval(temp_db_session_factory):
    adapter = SharedDBCommunicationIntelligenceAdapter(session_factory=temp_db_session_factory)
    engine = CommunicationAnalysisEngine(intelligence_adapter=adapter)

    with temp_db_session_factory() as session:
        session.add_all(
            [
                CommunicationFlag(
                    suspicious_upi_id="validated.scam@upi",
                    risk_score=85.0,
                    risk_level="HIGH",
                    evidence_status="VALIDATED",
                ),
                CommunicationFlag(
                    suspicious_upi_id="rejected.fp@upi",
                    risk_score=40.0,
                    risk_level="MEDIUM",
                    evidence_status="REJECTED",
                ),
                CommunicationFlag(
                    suspicious_upi_id="reported.only@upi",
                    risk_score=65.0,
                    risk_level="HIGH",
                    evidence_status="REPORTED",
                ),
                ReceiverRiskProfile(
                    receiver_upi_id="validated.scam@upi",
                    risk_score=85.0,
                    total_reports=2,
                    validated_reports=2,
                ),
            ]
        )
        session.commit()

    # Re-submitting VALIDATED and REJECTED UPIs must preserve their statuses
    engine.analyze_message("Pay ₹100 processing fee to validated.scam@upi to claim prize.")
    engine.analyze_message("Pay ₹100 processing fee to rejected.fp@upi to claim prize.")

    with temp_db_session_factory() as session:
        val_rows = (
            session.query(CommunicationFlag)
            .filter(CommunicationFlag.suspicious_upi_id == "validated.scam@upi")
            .all()
        )
        rej_rows = (
            session.query(CommunicationFlag)
            .filter(CommunicationFlag.suspicious_upi_id == "rejected.fp@upi")
            .all()
        )
        assert len(val_rows) == 1 and val_rows[0].evidence_status == "VALIDATED"
        assert len(rej_rows) == 1 and rej_rows[0].evidence_status == "REJECTED"

    # Module 1 lookup checks
    assert adapter.lookup_upi_reputation("validated.scam@upi")["status"] == "VALIDATED_REPORTS"
    assert adapter.lookup_upi_reputation("reported.only@upi")["status"] == "UNVERIFIED_REPORTS"
    assert adapter.lookup_upi_reputation("rejected.fp@upi")["status"] == "UNKNOWN"

    # Karthik transaction intelligence checks
    val_intel = adapter.get_receiver_transaction_intelligence("validated.scam@upi")
    assert val_intel["status"] == "AVAILABLE"
    assert val_intel["validated_reports"] == 2
    assert val_intel["verified_reports"] == 2
    assert len(val_intel["signals"]) > 0

    tx_val = _assess_transaction("validated.scam@upi", val_intel)
    assert tx_val["risk_score"] >= 50
    assert any("2 validated fraud reports" in r.lower() for r in tx_val["reasons"])

    # REJECTED and REPORTED must contribute 0 validated fraud reports in Karthik's module
    rej_intel = adapter.get_receiver_transaction_intelligence("rejected.fp@upi")
    assert rej_intel["validated_reports"] == 0
    assert rej_intel["signals"] == []
    tx_rej = _assess_transaction("rejected.fp@upi", rej_intel)
    assert not any("validated fraud reports" in r.lower() for r in tx_rej["reasons"])

    rep_intel = adapter.get_receiver_transaction_intelligence("reported.only@upi")
    assert rep_intel["validated_reports"] == 0
    assert rep_intel["reported_reports"] == 1
    assert rep_intel["signals"] == []


def test_shared_db_unavailable_returns_unavailable(temp_db_session_factory):
    adapter = SharedDBCommunicationIntelligenceAdapter(
        session_factory=temp_db_session_factory,
        available=False,
    )
    assert adapter.lookup_upi_reputation("any@upi")["status"] == "UNAVAILABLE"
    assert adapter.submit_indicators(["any@upi"], [], "HIGH", 80) == "SHARED_DB_UNAVAILABLE"
    tx_intel = adapter.get_receiver_transaction_intelligence("any@upi")
    assert tx_intel["status"] == "UNAVAILABLE"
    assert tx_intel["validated_reports"] == 0
