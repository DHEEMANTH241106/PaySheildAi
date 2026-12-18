from abc import ABC, abstractmethod
from typing import Callable, Dict, List, Optional

from sqlalchemy import func

from database.connection import SessionLocal
from database.tables import CommunicationFlag
from services.communication.config import logger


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
    def __init__(self, session_factory: Optional[Callable] = None):
        self.session_factory = session_factory or SessionLocal

    def lookup_upi_reputation(self, upi_id: str) -> Dict:
        db = self.session_factory()
        try:
            flags = (
                db.query(CommunicationFlag)
                .filter(func.lower(CommunicationFlag.suspicious_upi_id) == upi_id.lower())
                .all()
            )
            statuses = {(flag.evidence_status or "UNVERIFIED").upper() for flag in flags}
            validated = sum(
                1 for flag in flags
                if (flag.evidence_status or "UNVERIFIED").upper() == "VALIDATED"
            )
            unverified = sum(
                1 for flag in flags
                if (flag.evidence_status or "UNVERIFIED").upper() in ("UNVERIFIED", "REPORTED")
            )

            if validated > 0:
                status = "VALIDATED_REPORTS"
            elif unverified > 0:
                status = "UNVERIFIED_REPORTS"
            elif statuses:
                status = "UNKNOWN"
            else:
                status = "UNKNOWN"

            return {
                "upi_id": upi_id,
                "status": status,
                "validated_reports": validated,
                "unverified_reports": unverified,
                "source": "SHARED_DATABASE",
            }
        except Exception as exc:
            logger.exception("Shared database UPI reputation lookup failed")
            return {
                "upi_id": upi_id,
                "status": "UNAVAILABLE",
                "validated_reports": 0,
                "unverified_reports": 0,
                "source": "SHARED_DATABASE_UNAVAILABLE",
            }
        finally:
            db.close()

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
        db = self.session_factory()
        try:
            submitted = False

            for upi_id in upi_ids:
                existing_flags = (
                    db.query(CommunicationFlag)
                    .filter(func.lower(CommunicationFlag.suspicious_upi_id) == upi_id.lower())
                    .all()
                )
                reusable = next(
                    (
                        flag for flag in existing_flags
                        if (flag.evidence_status or "UNVERIFIED").upper()
                        in ("UNVERIFIED", "REPORTED", "VALIDATED")
                    ),
                    None,
                )

                if reusable:
                    reusable.risk_score = max(float(reusable.risk_score or 0), float(risk_score))
                    reusable.risk_level = risk_level
                    if not reusable.message_text:
                        reusable.message_text = None
                else:
                    db.add(
                        CommunicationFlag(
                            message_text=None,
                            suspicious_upi_id=upi_id.lower(),
                            suspicious_url=None,
                            risk_score=float(risk_score),
                            risk_level=risk_level,
                            evidence_status="UNVERIFIED",
                        )
                    )
                submitted = True

            for url in urls:
                existing_url = (
                    db.query(CommunicationFlag)
                    .filter(
                        CommunicationFlag.suspicious_upi_id.is_(None),
                        CommunicationFlag.suspicious_url == url,
                    )
                    .first()
                )
                if existing_url:
                    existing_url.risk_score = max(float(existing_url.risk_score or 0), float(risk_score))
                    existing_url.risk_level = risk_level
                else:
                    db.add(
                        CommunicationFlag(
                            message_text=None,
                            suspicious_upi_id=None,
                            suspicious_url=url,
                            risk_score=float(risk_score),
                            risk_level=risk_level,
                            evidence_status="UNVERIFIED",
                        )
                    )
                submitted = True

            db.commit()
            return "INDICATOR_SUBMITTED" if submitted else "NO_INDICATORS_TO_SUBMIT"
        except Exception:
            db.rollback()
            logger.exception("Shared database intelligence submission failed")
            return "SHARED_DB_UNAVAILABLE"
        finally:
            db.close()


# Default alias used by CommunicationAnalysisEngine in local development
CommunicationIntelligenceAdapter = SharedDBCommunicationIntelligenceAdapter
