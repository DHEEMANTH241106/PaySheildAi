"""Shared persistence and lookup for communication fraud indicators."""
import hashlib
import logging
import uuid
from typing import Callable, List, Optional

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.tables import CommunicationFlag
from schemas.fraud_intelligence import (
    FraudIntelligenceResult,
    FraudIntelligenceSignal,
    FraudIndicator,
    IndicatorSubmission,
)

logger = logging.getLogger("fraud_intelligence")


class FraudIntelligenceService:
    def __init__(self, session_factory: Optional[Callable] = None):
        self.session_factory = session_factory or SessionLocal

    def lookup_upi_reputation(self, upi_id: str):
        db = self.session_factory()
        try:
            flags = (
                db.query(CommunicationFlag)
                .filter(
                    func.lower(CommunicationFlag.suspicious_upi_id)
                    == upi_id.strip().lower()
                )
                .all()
            )
            validated_count = sum(
                1
                for flag in flags
                if (flag.evidence_status or "UNVERIFIED").upper() == "VALIDATED"
            )
            unverified_count = sum(
                1
                for flag in flags
                if (flag.evidence_status or "UNVERIFIED").upper()
                in ("UNVERIFIED", "REPORTED")
            )
            status = (
                "VALIDATED_REPORTS"
                if validated_count
                else "UNVERIFIED_REPORTS"
                if unverified_count
                else "UNKNOWN"
            )
            return {
                "upi_id": upi_id,
                "status": status,
                "validated_reports": validated_count,
                "unverified_reports": unverified_count,
                "source": "SHARED_DATABASE",
            }
        except SQLAlchemyError:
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

        try:
            submission = IndicatorSubmission(
                analysis_id=analysis_id or f"COMM-{uuid.uuid4().hex[:10].upper()}",
                indicators=[
                    *(
                        FraudIndicator(indicator_type="UPI", value=value)
                        for value in upi_ids
                    ),
                    *(
                        FraudIndicator(indicator_type="URL", value=value)
                        for value in urls
                    ),
                ],
                risk_level=risk_level,
                risk_score=risk_score,
            )
        except ValueError:
            logger.exception("Invalid fraud intelligence indicator submission")
            return "INVALID_INDICATOR_SUBMISSION"

        if submission.risk_level == "LOW":
            return "NOT_SUBMITTED_LOW_RISK"

        db = self.session_factory()
        try:
            return self.persist_indicators(db, submission)
        finally:
            db.close()

    def persist_indicators(
        self, db: Session, submission: IndicatorSubmission
    ) -> str:
        unique_indicators = {}
        for indicator in submission.indicators:
            normalized = self._normalize_indicator(indicator)
            key = self._indicator_key(indicator.indicator_type, normalized)
            unique_indicators[key] = (indicator, normalized)

        if not unique_indicators:
            return "NO_INDICATORS_TO_SUBMIT"

        try:
            for key, (indicator, normalized) in unique_indicators.items():
                existing = (
                    db.query(CommunicationFlag)
                    .filter_by(
                        analysis_id=submission.analysis_id,
                        indicator_key=key,
                    )
                    .first()
                )
                if existing:
                    previous_score = float(existing.risk_score or 0)
                    existing.risk_score = max(
                        previous_score,
                        float(submission.risk_score),
                    )
                    if submission.risk_score >= previous_score:
                        existing.risk_level = submission.risk_level
                    continue

                db.add(
                    CommunicationFlag(
                        message_text=None,
                        suspicious_upi_id=(
                            normalized
                            if indicator.indicator_type == "UPI"
                            else None
                        ),
                        suspicious_url=(
                            normalized
                            if indicator.indicator_type == "URL"
                            else None
                        ),
                        analysis_id=submission.analysis_id,
                        indicator_key=key,
                        risk_score=float(submission.risk_score),
                        risk_level=submission.risk_level,
                        evidence_status=submission.lifecycle_status,
                    )
                )
            db.commit()
            return "INDICATOR_SUBMITTED"
        except IntegrityError:
            db.rollback()
            if self._submission_already_persisted(db, submission, unique_indicators):
                return "INDICATOR_SUBMITTED"
            logger.exception("Duplicate-protected fraud indicator write failed")
            return "SHARED_DB_UNAVAILABLE"
        except SQLAlchemyError:
            db.rollback()
            logger.exception("Shared database intelligence submission failed")
            return "SHARED_DB_UNAVAILABLE"

    def get_fraud_intelligence(self, db: Session, receiver_upi_id: str):
        try:
            flags = (
                db.query(CommunicationFlag)
                .filter(
                    func.lower(CommunicationFlag.suspicious_upi_id)
                    == receiver_upi_id.strip().lower()
                )
                .all()
            )
            validated = []
            reported = []
            unverified = []
            for flag in flags:
                status = (flag.evidence_status or "UNVERIFIED").upper()
                indicator_type, indicator_value = self._flag_indicator(flag)
                signal = FraudIntelligenceSignal(
                    flag_id=flag.id,
                    analysis_id=flag.analysis_id,
                    indicator_type=indicator_type,
                    indicator_value=indicator_value,
                    risk_score=float(flag.risk_score or 0),
                    risk_level=flag.risk_level,
                    evidence_status=status,
                ).model_dump()
                if status == "VALIDATED":
                    validated.append(signal)
                elif status == "REPORTED":
                    reported.append(signal)
                elif status == "UNVERIFIED":
                    unverified.append(signal)

            return FraudIntelligenceResult(
                status="AVAILABLE",
                signals=validated + reported + unverified,
                validated_reports=len(validated),
                verified_reports=len(validated),
                reported_reports=len(reported),
                unverified_reports=len(unverified),
            ).model_dump()
        except SQLAlchemyError:
            logger.exception("Fraud intelligence database query failed")
            return FraudIntelligenceResult(status="UNAVAILABLE").model_dump()

    @staticmethod
    def _normalize_indicator(indicator: FraudIndicator) -> str:
        value = indicator.value.strip()
        return value.lower() if indicator.indicator_type == "UPI" else value

    @staticmethod
    def _indicator_key(indicator_type: str, normalized_value: str) -> str:
        raw_key = f"{indicator_type}:{normalized_value}".encode("utf-8")
        return hashlib.sha256(raw_key).hexdigest()

    @staticmethod
    def _flag_indicator(flag: CommunicationFlag):
        if flag.suspicious_upi_id is not None:
            return "UPI", flag.suspicious_upi_id
        if flag.suspicious_url is not None:
            return "URL", flag.suspicious_url
        return "UPI", ""

    @staticmethod
    def _submission_already_persisted(db, submission, unique_indicators):
        if not unique_indicators:
            return False
        persisted = {
            key
            for (key,) in db.query(CommunicationFlag.indicator_key)
            .filter(
                CommunicationFlag.analysis_id == submission.analysis_id,
                CommunicationFlag.indicator_key.in_(unique_indicators),
            )
            .all()
        }
        return persisted == set(unique_indicators)