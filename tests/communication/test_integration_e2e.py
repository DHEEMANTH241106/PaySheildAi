import sqlite3
from datetime import datetime
from typing import Dict, List

from backend.services.communication.analysis_engine import CommunicationAnalysisEngine
from backend.services.communication.intelligence_adapter import (
    BaseCommunicationIntelligenceAdapter,
)
from backend.services.transaction.assessment import RiskAssessmentService
from backend.services.transaction.sender_profile import (
    ReceiverProfileService,
    SenderProfileService,
)


class IsolatedSharedIntelligenceHarness(BaseCommunicationIntelligenceAdapter):
    """
    Isolated in-memory SQLite test harness simulating the agreed lifecycle
    (UNVERIFIED, REPORTED, VALIDATED, REJECTED) between Module 1 and Module 2.
    Used strictly for isolated integration testing without modifying any
    production/shared database or Karthik's module files.
    """

    def __init__(self, available: bool = True):
        self.available = available
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(
            """
            CREATE TABLE test_indicators (
                upi_id TEXT PRIMARY KEY,
                lifecycle_status TEXT NOT NULL,
                report_count INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        self.conn.commit()

    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        if not self.available:
            return {
                "upi_id": upi_id,
                "status": "UNAVAILABLE",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "UNAVAILABLE",
            }

        row = self.conn.execute(
            "SELECT lifecycle_status, report_count FROM test_indicators WHERE upi_id = ?",
            (upi_id.lower(),),
        ).fetchone()

        if not row:
            return {
                "upi_id": upi_id,
                "status": "UNKNOWN",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "ISOLATED_TEST_DB",
            }

        lifecycle_status, report_count = row
        if lifecycle_status == "VALIDATED":
            return {
                "upi_id": upi_id,
                "status": "VALIDATED_REPORTS",
                "validated_reports": report_count,
                "unverified_reports": 0,
                "source": "ISOLATED_TEST_DB",
            }
        if lifecycle_status in ("UNVERIFIED", "REPORTED"):
            return {
                "upi_id": upi_id,
                "status": "UNVERIFIED_REPORTS",
                "validated_reports": 0,
                "unverified_reports": report_count,
                "source": "ISOLATED_TEST_DB",
            }
        # REJECTED indicators must not contribute as fraud reports
        return {
            "upi_id": upi_id,
            "status": "UNKNOWN",
            "validated_reports": 0,
            "unverified_reports": 0,
            "source": "ISOLATED_TEST_DB",
        }

    def submit_indicators(
        self,
        upi_ids: List[str],
        urls: List[str],
        risk_level: str,
        risk_score: int,
        analysis_id: str = None,
    ) -> str:
        if not upi_ids and not urls:
            return "NO_INDICATORS_TO_SUBMIT"
        if risk_level == "LOW":
            return "NOT_SUBMITTED_LOW_RISK"
        if not self.available:
            return "SHARED_DB_UNAVAILABLE"

        for upi_id in upi_ids:
            key = upi_id.lower()
            existing = self.conn.execute(
                "SELECT report_count FROM test_indicators WHERE upi_id = ?",
                (key,),
            ).fetchone()
            if existing:
                self.conn.execute(
                    "UPDATE test_indicators SET report_count = report_count + 1 WHERE upi_id = ?",
                    (key,),
                )
            else:
                self.conn.execute(
                    "INSERT INTO test_indicators (upi_id, lifecycle_status, report_count) VALUES (?, 'UNVERIFIED', 1)",
                    (key,),
                )
        self.conn.commit()
        return "INDICATOR_SUBMITTED"

    def set_lifecycle(self, upi_id: str, lifecycle_status: str, report_count: int = 1) -> None:
        self.conn.execute(
            """
            INSERT INTO test_indicators (upi_id, lifecycle_status, report_count)
            VALUES (?, ?, ?)
            ON CONFLICT(upi_id) DO UPDATE SET
                lifecycle_status = excluded.lifecycle_status,
                report_count = excluded.report_count
            """,
            (upi_id.lower(), lifecycle_status, report_count),
        )
        self.conn.commit()

    def get_transaction_intelligence(self, receiver_upi_id: str) -> Dict:
        """Bridge matching Karthik's IntelligenceAdapter.get_fraud_intelligence() contract."""
        if not self.available:
            return {
                "status": "UNAVAILABLE",
                "signals": [],
                "validated_reports": 0,
                "verified_reports": 0,
            }
        rep = self.lookup_upi_reputation(receiver_upi_id)
        validated = rep["validated_reports"]
        signals = ["VALIDATED_COMMUNICATION_FRAUD"] if validated > 0 else []
        return {
            "status": "AVAILABLE",
            "signals": signals,
            "validated_reports": validated,
            "verified_reports": validated,
        }


def _assess_transaction_with_intel(receiver_upi_id: str, intel: Dict) -> Dict:
    sender_profile = SenderProfileService().get_sender_profile("USER-E2E-001")
    receiver_risk = ReceiverProfileService().get_receiver_risk(receiver_upi_id)
    tx_data = {
        "transaction_id": "TXN-E2E-001",
        "sender_id": "USER-E2E-001",
        "receiver_upi_id": receiver_upi_id,
        "amount": 500.0,
        "currency": "INR",
        "transaction_type": "P2P",
        "timestamp": datetime.now().isoformat(),
        "payment_purpose": "personal",
    }
    return RiskAssessmentService().assess(sender_profile, receiver_risk, intel, tx_data)


def test_e2e_new_upi_submission_and_duplicate_handling():
    harness = IsolatedSharedIntelligenceHarness()
    engine = CommunicationAnalysisEngine(intelligence_adapter=harness)

    msg = "Congratulations! You won ₹5,000 cashback. Pay ₹100 processing fee to scammer99@upi."
    res1 = engine.analyze_message(msg)
    assert "scammer99@upi" in res1["extracted_upi_ids"]
    assert res1["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"

    # Duplicate submission increments report_count without creating duplicate row
    res2 = engine.analyze_message(msg)
    assert res2["fraud_intelligence_status"] == "INDICATOR_SUBMITTED"
    rows = harness.conn.execute(
        "SELECT lifecycle_status, report_count FROM test_indicators WHERE upi_id = 'scammer99@upi'"
    ).fetchall()
    assert len(rows) == 1
    assert rows[0] == ("UNVERIFIED", 2)


def test_e2e_lifecycle_statuses_and_karthik_transaction_assessment():
    harness = IsolatedSharedIntelligenceHarness()
    engine = CommunicationAnalysisEngine(intelligence_adapter=harness)
    upi = "lifecycle.test@upi"

    # 1. UNVERIFIED: must NOT be counted as validated in Karthik's module
    harness.set_lifecycle(upi, "UNVERIFIED", report_count=1)
    assert engine.upi_extractor.extract_and_lookup(f"Pay {upi}", harness)["upi_reputations"][0]["status"] == "UNVERIFIED_REPORTS"
    tx_unverified = _assess_transaction_with_intel(upi, harness.get_transaction_intelligence(upi))
    assert not any("validated fraud reports" in r.lower() for r in tx_unverified["reasons"])

    # 2. REPORTED: must NOT be counted as validated in Karthik's module
    harness.set_lifecycle(upi, "REPORTED", report_count=2)
    assert engine.upi_extractor.extract_and_lookup(f"Pay {upi}", harness)["upi_reputations"][0]["status"] == "UNVERIFIED_REPORTS"
    tx_reported = _assess_transaction_with_intel(upi, harness.get_transaction_intelligence(upi))
    assert not any("validated fraud reports" in r.lower() for r in tx_reported["reasons"])

    # 3. VALIDATED: Karthik retrieves validated intelligence and flags transaction
    harness.set_lifecycle(upi, "VALIDATED", report_count=3)
    assert engine.upi_extractor.extract_and_lookup(f"Pay {upi}", harness)["upi_reputations"][0]["status"] == "VALIDATED_REPORTS"
    tx_intel = harness.get_transaction_intelligence(upi)
    assert tx_intel["validated_reports"] == 3
    assert tx_intel["verified_reports"] == 3
    assert len(tx_intel["signals"]) > 0
    tx_validated = _assess_transaction_with_intel(upi, tx_intel)
    assert tx_validated["risk_score"] >= 50
    assert any("3 validated fraud reports" in r.lower() for r in tx_validated["reasons"])

    # 4. REJECTED: must NOT contribute as validated fraud reports
    harness.set_lifecycle(upi, "REJECTED", report_count=3)
    assert engine.upi_extractor.extract_and_lookup(f"Pay {upi}", harness)["upi_reputations"][0]["status"] == "UNKNOWN"
    tx_rejected = _assess_transaction_with_intel(upi, harness.get_transaction_intelligence(upi))
    assert not any("validated fraud reports" in r.lower() for r in tx_rejected["reasons"])


def test_e2e_database_unavailable_graceful_handling():
    harness = IsolatedSharedIntelligenceHarness(available=False)
    engine = CommunicationAnalysisEngine(intelligence_adapter=harness)

    res = engine.analyze_message("Pay ₹100 processing fee to offline@upi to claim prize.")
    assert res["fraud_intelligence_status"] == "SHARED_DB_UNAVAILABLE"
    assert res["details"]["upi_reputations"][0]["status"] == "UNAVAILABLE"

    tx_intel = harness.get_transaction_intelligence("offline@upi")
    assert tx_intel["status"] == "UNAVAILABLE"
    assert tx_intel["validated_reports"] == 0
