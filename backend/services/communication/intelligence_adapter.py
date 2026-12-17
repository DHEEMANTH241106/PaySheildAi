from abc import ABC, abstractmethod
from typing import Callable, Dict, List, Optional
from urllib.parse import urlparse, urlunparse
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from backend.database.connection import SessionLocal
from backend.database.tables import CommunicationFlag, ReceiverRiskProfile
from backend.services.communication.config import logger


def _normalize_url(url: str) -> str:
    cleaned = url.strip()
    target = cleaned if cleaned.lower().startswith(("http://", "https://")) else f"http://{cleaned}"
    try:
        parsed = urlparse(target)
        return urlunparse(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path,
                parsed.params,
                parsed.query,
                parsed.fragment,
            )
        )
    except ValueError:
        return cleaned.lower()


class BaseCommunicationIntelligenceAdapter(ABC):
    """Abstract interface for shared fraud intelligence integration."""

    @abstractmethod
    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        """
        Query reputation status for an extracted UPI ID.
        Possible statuses: CONFIRMED_FLAGGED, VALIDATED_REPORTS,
        UNVERIFIED_REPORTS, UNKNOWN, UNAVAILABLE.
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
        Must not claim INDICATOR_SUBMITTED unless persistence succeeds.
        """


class MockCommunicationIntelligenceAdapter(BaseCommunicationIntelligenceAdapter):
    """
    Local in-memory mock implementation for development and unit/API testing.
    Does not create a separate SQLite database or touch payshield.db.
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
            "Recorded %d UPI(s) and %d URL(s) in local mock intelligence store.",
            len(upi_ids),
            len(urls),
        )
        return "MOCK_RECORDED_SHARED_DB_PENDING"


class SharedDBCommunicationIntelligenceAdapter(BaseCommunicationIntelligenceAdapter):
    """
    Shared SQLAlchemy adapter using Dheemanth's central database session
    (`backend.database.connection.SessionLocal`) and models (`CommunicationFlag`,
    `ReceiverRiskProfile`).
    """

    def __init__(
        self,
        session_factory: Callable = SessionLocal,
        available: bool = True,
    ):
        self.session_factory = session_factory
        self.available = available

    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        if not self.available:
            return {
                "upi_id": upi_id,
                "status": "UNAVAILABLE",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "UNAVAILABLE",
            }

        normalized_upi = upi_id.strip().lower()
        session = self.session_factory()
        try:
            flags = (
                session.query(CommunicationFlag)
                .filter(func.lower(CommunicationFlag.suspicious_upi_id) == normalized_upi)
                .all()
            )
            profile = (
                session.query(ReceiverRiskProfile)
                .filter(func.lower(ReceiverRiskProfile.receiver_upi_id) == normalized_upi)
                .first()
            )

            validated_count = sum(1 for f in flags if f.evidence_status == "VALIDATED")
            reported_count = sum(1 for f in flags if f.evidence_status == "REPORTED")
            unverified_count = sum(1 for f in flags if f.evidence_status == "UNVERIFIED")
            profile_validated = int(profile.validated_reports or 0) if profile else 0
            effective_validated = max(validated_count, profile_validated)

            if effective_validated > 0:
                status = "CONFIRMED_FLAGGED" if effective_validated >= 3 else "VALIDATED_REPORTS"
            elif (reported_count + unverified_count) > 0:
                status = "UNVERIFIED_REPORTS"
            else:
                # Covers both no records and REJECTED-only records (zero fraud risk)
                status = "UNKNOWN"

            return {
                "upi_id": upi_id,
                "status": status,
                "validated_reports": effective_validated,
                "unverified_reports": reported_count + unverified_count,
                "source": "SHARED_DB",
            }
        except SQLAlchemyError as exc:
            logger.error(f"Database error during UPI reputation lookup: {type(exc).__name__}")
            return {
                "upi_id": upi_id,
                "status": "UNAVAILABLE",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "UNAVAILABLE",
            }
        finally:
            session.close()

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
            return "SHARED_DB_UNAVAILABLE"

        session = self.session_factory()
        try:
            seen_upis = set()
            for raw_upi in upi_ids:
                norm_upi = raw_upi.strip().lower()
                if not norm_upi or norm_upi in seen_upis:
                    continue
                seen_upis.add(norm_upi)

                existing_upi = (
                    session.query(CommunicationFlag)
                    .filter(func.lower(CommunicationFlag.suspicious_upi_id) == norm_upi)
                    .first()
                )
                if existing_upi is None:
                    session.add(
                        CommunicationFlag(
                            message_text=None,
                            suspicious_upi_id=norm_upi,
                            suspicious_url=None,
                            risk_score=float(risk_score),
                            risk_level=risk_level,
                            evidence_status="UNVERIFIED",
                        )
                    )

            seen_urls = set()
            for raw_url in urls:
                norm_url = _normalize_url(raw_url)
                if not norm_url or norm_url in seen_urls:
                    continue
                seen_urls.add(norm_url)

                existing_url = (
                    session.query(CommunicationFlag)
                    .filter(CommunicationFlag.suspicious_url == norm_url)
                    .first()
                )
                if existing_url is None:
                    session.add(
                        CommunicationFlag(
                            message_text=None,
                            suspicious_upi_id=None,
                            suspicious_url=norm_url,
                            risk_score=float(risk_score),
                            risk_level=risk_level,
                            evidence_status="UNVERIFIED",
                        )
                    )

            session.commit()
            logger.info(
                "Persisted communication indicators to shared DB (analysis_id=%s).",
                analysis_id,
            )
            return "INDICATOR_SUBMITTED"
        except SQLAlchemyError as exc:
            session.rollback()
            logger.error(f"Database error during indicator submission: {type(exc).__name__}")
            return "SHARED_DB_UNAVAILABLE"
        finally:
            session.close()

    def get_receiver_transaction_intelligence(self, receiver_upi_id: str) -> Dict:
        """
        Return intelligence in Karthik's expected transaction-module format,
        strictly separating VALIDATED signals from REPORTED/UNVERIFIED/REJECTED.
        """
        if not self.available:
            return {
                "status": "UNAVAILABLE",
                "signals": [],
                "validated_reports": 0,
                "reported_reports": 0,
                "unverified_reports": 0,
                "verified_reports": 0,
            }

        normalized_upi = receiver_upi_id.strip().lower()
        session = self.session_factory()
        try:
            flags = (
                session.query(CommunicationFlag)
                .filter(func.lower(CommunicationFlag.suspicious_upi_id) == normalized_upi)
                .all()
            )
            profile = (
                session.query(ReceiverRiskProfile)
                .filter(func.lower(ReceiverRiskProfile.receiver_upi_id) == normalized_upi)
                .first()
            )

            validated_count = sum(1 for f in flags if f.evidence_status == "VALIDATED")
            reported_count = sum(1 for f in flags if f.evidence_status == "REPORTED")
            unverified_count = sum(1 for f in flags if f.evidence_status == "UNVERIFIED")
            profile_validated = int(profile.validated_reports or 0) if profile else 0
            effective_validated = max(validated_count, profile_validated)

            signals = ["VALIDATED_COMMUNICATION_FRAUD"] if effective_validated > 0 else []

            return {
                "status": "AVAILABLE",
                "signals": signals,
                "validated_reports": effective_validated,
                "reported_reports": reported_count,
                "unverified_reports": unverified_count,
                "verified_reports": effective_validated,
            }
        except SQLAlchemyError as exc:
            logger.error(f"Database error during transaction intelligence lookup: {type(exc).__name__}")
            return {
                "status": "UNAVAILABLE",
                "signals": [],
                "validated_reports": 0,
                "reported_reports": 0,
                "unverified_reports": 0,
                "verified_reports": 0,
            }
        finally:
            session.close()


# Default alias used by CommunicationAnalysisEngine in local development
CommunicationIntelligenceAdapter = MockCommunicationIntelligenceAdapter
