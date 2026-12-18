"""Direct integration with PayShield's shared transaction risk engine."""

from datetime import datetime, timezone

from merchant_protection.config import DEMO_MODE
from merchant_protection.mocks.mock_risk import assess_demo_transaction

from services.transaction.sender_profile import (
    SenderProfileService,
    ReceiverProfileService,
)
from services.transaction.intelligence_adapter import IntelligenceAdapter
from services.transaction.assessment import RiskAssessmentService


sender_service = SenderProfileService()
receiver_service = ReceiverProfileService()
intelligence_service = IntelligenceAdapter()
assessment_service = RiskAssessmentService()


def assess_transaction(
    db,
    transaction_reference: str,
    sender_id: str = "",
    amount_paise: int = 0,
    receiver_upi_id: str = "",
    payment_timestamp=None,
):
    """Assess a merchant payment using the shared transaction engine."""

    # Preserve the explicit high-risk demonstration scenario.
    if DEMO_MODE and sender_id == "demo-high-risk":
        return assess_demo_transaction(transaction_reference, sender_id)

    try:
        # Retrieve real sender history when a registered user exists.
        try:
            sender_profile = sender_service.get_sender_profile(db, sender_id)
        except ValueError:
            sender_profile = {
                "sender_id": str(sender_id),
                "avg_amount": 0.0,
                "recent_velocity": 0,
                "is_new_user": True,
                "history_count": 0,
                "known_receivers": [],
                "history_availability": "NO_HISTORY",
            }

        # Retrieve receiver reputation and shared communication intelligence.
        receiver_risk = receiver_service.get_receiver_risk(
            db, receiver_upi_id
        )

        intelligence = intelligence_service.get_fraud_intelligence(
            db, receiver_upi_id
        )

        # Convert paise into rupees.
        amount = float(amount_paise) / 100.0

        if payment_timestamp is None:
            payment_timestamp = datetime.now(timezone.utc)
        elif isinstance(payment_timestamp, str):
            payment_timestamp = datetime.fromisoformat(
                payment_timestamp.replace("Z", "+00:00")
            )

        transaction_data = {
            "transaction_id": transaction_reference,
            "receiver_upi_id": receiver_upi_id,
            "amount": amount,
            "timestamp": payment_timestamp,
        }

        result = assessment_service.assess(
            sender_profile=sender_profile,
            receiver_risk=receiver_risk,
            intelligence=intelligence,
            transaction_data=transaction_data,
        )

        return {
            "transaction_id": transaction_reference,
            "risk_level": result["risk_level"],
            "risk_score": result["risk_score"],
            "reasons": result["reasons"],
            "recommended_action": result["recommended_action"],
            "source": "SHARED_TRANSACTION_ENGINE",
            "assessment_method": result["method"],
            "ml_probability": result["ml_probability"],
            "history_availability": sender_profile["history_availability"],
        }

    except Exception:
        import logging
        logging.getLogger(__name__).exception(
            "Shared transaction risk assessment failed"
        )
        return None
