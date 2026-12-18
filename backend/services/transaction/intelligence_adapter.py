from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database.tables import CommunicationFlag
from services.transaction.config import logger


class IntelligenceAdapter:

    def get_fraud_intelligence(
        self,
        db: Session,
        receiver_upi_id: str
    ):
        logger.info(
            f"Querying fraud intelligence for receiver: {receiver_upi_id}"
        )

        try:
            flags = (
                db.query(CommunicationFlag)
                .filter(
                    CommunicationFlag.suspicious_upi_id == receiver_upi_id
                )
                .all()
            )

            validated = []
            reported = []
            unverified = []

            for flag in flags:
                status = (flag.evidence_status or "UNVERIFIED").upper()

                signal = {
                    "flag_id": flag.id,
                    "risk_score": float(flag.risk_score or 0),
                    "risk_level": flag.risk_level,
                    "evidence_status": status,
                    "suspicious_url": flag.suspicious_url
                }

                if status == "VALIDATED":
                    validated.append(signal)

                elif status == "REPORTED":
                    reported.append(signal)

                elif status == "UNVERIFIED":
                    unverified.append(signal)

                # REJECTED and unknown statuses are excluded.

            return {
                "status": "AVAILABLE",
                "signals": validated + reported + unverified,
                "validated_reports": len(validated),
                "verified_reports": len(validated),
                "reported_reports": len(reported),
                "unverified_reports": len(unverified)
            }

        except SQLAlchemyError:
            logger.exception("Fraud intelligence database query failed")

            return {
                "status": "UNAVAILABLE",
                "signals": [],
                "validated_reports": 0,
                "verified_reports": 0,
                "reported_reports": 0,
                "unverified_reports": 0
            }

    def get_receiver_verification(
        self,
        receiver_upi_id: str
    ):
        logger.info(
            f"Receiver verification is not connected: {receiver_upi_id}"
        )

        return {
            "status": "UNAVAILABLE",
            "verified": False
        }
