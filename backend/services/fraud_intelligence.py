"""Shared persistence and lookup for communication fraud indicators."""
import hashlib
import logging
import time
import uuid
from typing import Callable, List, Optional

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.tables import CommunicationFlag, ReceiverRiskProfile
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
            validated_count, unverified_count = self._combined_report_counts(
                db, upi_id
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

    def get_receiver_risk(self, db: Session, receiver_upi_id: str):
        profile = (
            db.query(ReceiverRiskProfile)
            .filter(
                func.lower(ReceiverRiskProfile.receiver_upi_id)
                == receiver_upi_id.strip().lower()
            )
            .first()
        )
        validated_count, unverified_count = self._combined_report_counts(
            db, receiver_upi_id, profile=profile
        )
        reputation_status = (
            "CONFIRMED_FRAUD_SIGNAL"
            if validated_count
            else "SUSPICIOUS"
            if unverified_count
            else "NO_KNOWN_ADVERSE_EVIDENCE"
        )
        return {
            "receiver_upi_id": receiver_upi_id,
            "reputation_status": reputation_status,
            "fraud_report_count": validated_count + unverified_count,
            "validated_reports": validated_count,
            "unverified_reports": unverified_count,
            "risk_score": float(profile.risk_score or 0) if profile else 0.0,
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

        for attempt in range(3):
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
                if self._is_submission_persisted(
                    db, submission, unique_indicators
                ):
                    return "INDICATOR_SUBMITTED"
                logger.exception("Duplicate-protected fraud indicator write failed")
                return "SHARED_DB_UNAVAILABLE"
            except OperationalError as error:
                db.rollback()
                if self._is_submission_persisted(
                    db, submission, unique_indicators
                ):
                    return "INDICATOR_SUBMITTED"
                if self._is_database_locked(error) and attempt < 2:
                    time.sleep(0.025 * (attempt + 1))
                    continue
                logger.exception("Shared database intelligence submission failed")
                return "SHARED_DB_UNAVAILABLE"
            except SQLAlchemyError:
                db.rollback()
                if self._is_submission_persisted(
                    db, submission, unique_indicators
                ):
                    return "INDICATOR_SUBMITTED"
                logger.exception("Shared database intelligence submission failed")
                return "SHARED_DB_UNAVAILABLE"
        return "SHARED_DB_UNAVAILABLE"

    def get_fraud_intelligence(self, db: Session, receiver_upi_id: str):
        try:
            flags = (
                db.query(CommunicationFlag)
                .filter(
                    func.lower(CommunicationFlag.suspicious_upi_id)
                    == receiver_upi_id.strip().lower()
                )
                .order_by(CommunicationFlag.created_at.asc(), CommunicationFlag.id.asc())
                .all()
            )
            validated = []
            unverified = []
            distinct_flags = self._distinct_indicator_flags(flags)
            for flag, status in distinct_flags:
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
                elif status in ("REPORTED", "UNVERIFIED"):
                    unverified.append(signal)

            validated_count, unverified_count = self._combined_report_counts(
                db, receiver_upi_id
            )
            return FraudIntelligenceResult(
                status="AVAILABLE",
                signals=validated + unverified,
                validated_reports=validated_count,
                verified_reports=validated_count,
                reported_reports=0,
                unverified_reports=unverified_count,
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

    def _distinct_indicator_flags(self, flags):
        grouped = {}
        priorities = {
            "REJECTED": 0,
            "UNVERIFIED": 1,
            "REPORTED": 1,
            "VALIDATED": 2,
        }
        for flag in flags:
            status = (flag.evidence_status or "UNVERIFIED").upper()
            if status not in priorities:
                continue
            indicator_type, value = self._flag_indicator(flag)
            if not value:
                continue
            normalized = (
                value.strip().lower()
                if indicator_type == "UPI"
                else value.strip()
            )
            key = flag.indicator_key or self._indicator_key(
                indicator_type, normalized
            )
            previous = grouped.get(key)
            if previous is None or priorities[status] >= priorities[previous[1]]:
                grouped[key] = (flag, status)
        return [
            item
            for item in grouped.values()
            if item[1] != "REJECTED"
        ]

    def _combined_report_counts(self, db, upi_id, profile=None):
        if profile is None:
            profile = (
                db.query(ReceiverRiskProfile)
                .filter(
                    func.lower(ReceiverRiskProfile.receiver_upi_id)
                    == upi_id.strip().lower()
                )
                .first()
            )
        # Event-level evidence is authoritative; the aggregate profile is a
        # fallback for legacy receivers without communication flag rows.
        flags = (
            db.query(CommunicationFlag)
            .filter(
                func.lower(CommunicationFlag.suspicious_upi_id)
                == upi_id.strip().lower()
            )
            .order_by(CommunicationFlag.created_at.asc(), CommunicationFlag.id.asc())
            .all()
        )
        if flags:
            statuses = [
                status
                for _, status in self._distinct_indicator_flags(flags)
            ]
        else:
            profile_validated = int(profile.validated_reports or 0) if profile else 0
            profile_total = int(profile.total_reports or 0) if profile else 0
            return (
                profile_validated,
                max(profile_total - profile_validated, 0),
            )
        flag_validated = statuses.count("VALIDATED")
        flag_unverified = sum(
            status in ("UNVERIFIED", "REPORTED") for status in statuses
        )
        return flag_validated, flag_unverified

    def _is_submission_persisted(self, db, submission, unique_indicators):
        try:
            return self._submission_already_persisted(
                db, submission, unique_indicators
            )
        except SQLAlchemyError:
            return False

    @staticmethod
    def _is_database_locked(error):
        message = str(error.orig).lower()
        return "locked" in message or "busy" in message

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