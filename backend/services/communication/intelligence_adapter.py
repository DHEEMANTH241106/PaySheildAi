from abc import ABC, abstractmethod
from typing import Callable, Dict, List, Optional

from backend.services.communication.config import logger


class BaseCommunicationIntelligenceAdapter(ABC):
    """
    Abstract interface for shared fraud intelligence integration.

    Target central infrastructure (confirmed by Dheemanth, schema pending):
    - Shared database: backend/payshield.db
    - Central connection: backend/database/connection.py (engine, SessionLocal, Base)
    - Existing tables: communication_flags, receiver_risk_profiles
    - Indicator lifecycle: UNVERIFIED, REPORTED, VALIDATED, REJECTED
    """

    @abstractmethod
    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        """
        Query reputation status for an extracted UPI ID.
        Expected statuses: CONFIRMED_FLAGGED, VALIDATED_REPORTS,
        UNVERIFIED_REPORTS, UNKNOWN.
        """

    @abstractmethod
    def submit_indicators(
        self,
        upi_ids: List[str],
        urls: List[str],
        risk_level: str,
        risk_score: int,
        analysis_id: Optional[str] = None,
    ) -> str:
        """
        Submit extracted suspicious indicators to shared fraud intelligence.
        Must not claim INDICATOR_SUBMITTED unless a real DB write succeeds.
        """


class MockCommunicationIntelligenceAdapter(BaseCommunicationIntelligenceAdapter):
    """
    Local in-memory mock implementation for development and unit/API testing.
    Does not create a separate SQLite database or invent unconfirmed tables.
    """

    def __init__(
        self,
        available: bool = True,
        seed_records: Optional[Dict[str, Dict]] = None,
    ):
        self.available = available
        self._mock_upi_store: Dict[str, Dict] = {
            k.lower(): v for k, v in (seed_records or {}).items()
        }
        self._submitted_indicators: List[Dict] = []

    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        if not self.available:
            logger.warning("Mock intelligence adapter unavailable during UPI lookup.")
            return {
                "upi_id": upi_id,
                "status": "UNAVAILABLE",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "UNAVAILABLE",
            }

        record = self._mock_upi_store.get(upi_id.lower())
        if not record:
            return {
                "upi_id": upi_id,
                "status": "UNKNOWN",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "LOCAL_MOCK",
            }

        return {
            "upi_id": upi_id,
            "status": record.get("status", "UNKNOWN"),
            "validated_reports": int(record.get("validated_reports", 0)),
            "unverified_reports": int(record.get("unverified_reports", 0)),
            "source": "LOCAL_MOCK",
        }

    def submit_indicators(
        self,
        upi_ids: List[str],
        urls: List[str],
        risk_level: str,
        risk_score: int,
        analysis_id: Optional[str] = None,
    ) -> str:
        if not upi_ids and not urls:
            return "NO_INDICATORS_TO_SUBMIT"

        if risk_level == "LOW":
            return "NOT_SUBMITTED_LOW_RISK"

        if not self.available:
            logger.warning("Mock intelligence adapter unavailable; indicators not submitted.")
            return "SHARED_DB_UNAVAILABLE"

        self._submitted_indicators.append(
            {
                "analysis_id": analysis_id,
                "upi_ids": upi_ids,
                "urls": urls,
                "risk_level": risk_level,
                "risk_score": risk_score,
                "lifecycle_status": "UNVERIFIED",
            }
        )
        logger.info(
            "Recorded %d UPI(s) and %d URL(s) in local mock intelligence store (shared DB pending).",
            len(upi_ids),
            len(urls),
        )
        return "MOCK_RECORDED_SHARED_DB_PENDING"


class SharedDBCommunicationIntelligenceAdapter(BaseCommunicationIntelligenceAdapter):
    """
    Production adapter placeholder for Dheemanth's central SQLAlchemy session
    (`backend.database.connection.SessionLocal` -> `backend/payshield.db`).

    NOTE: Canonical column mappings for `communication_flags` and
    `receiver_risk_profiles`, and the semantics of `evidence_status`, are NOT
    yet finalized. Production SQL queries are intentionally withheld until
    schema confirmation.
    """

    def __init__(self, session_factory: Optional[Callable] = None):
        self.session_factory = session_factory
        self.schema_confirmed = False

    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        logger.warning(
            "SharedDBCommunicationIntelligenceAdapter is pending schema confirmation; returning UNKNOWN."
        )
        return {
            "upi_id": upi_id,
            "status": "UNKNOWN",
            "validated_reports": 0,
            "unverified_reports": 0,
            "source": "SHARED_DB_SCHEMA_PENDING",
        }

    def submit_indicators(
        self,
        upi_ids: List[str],
        urls: List[str],
        risk_level: str,
        risk_score: int,
        analysis_id: Optional[str] = None,
    ) -> str:
        if not upi_ids and not urls:
            return "NO_INDICATORS_TO_SUBMIT"
        if risk_level == "LOW":
            return "NOT_SUBMITTED_LOW_RISK"
        logger.warning(
            "SharedDBCommunicationIntelligenceAdapter write skipped: shared schema not yet confirmed."
        )
        return "SHARED_DB_SCHEMA_PENDING"


# Default alias used by CommunicationAnalysisEngine in local development
CommunicationIntelligenceAdapter = MockCommunicationIntelligenceAdapter
