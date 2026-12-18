
from services.transaction.config import logger


class RiskRuleEngine:

    def evaluate_rules(
        self,
        sender_profile,
        receiver_risk,
        intelligence,
        transaction
    ):
        logger.info("Evaluating risk rules")

        reasons = []
        score = 0

        # Rule 1: Amount deviation
        avg_amount = sender_profile.get("avg_amount", 0)
        history_count = sender_profile.get("history_count", 0)

        # A large transaction is only contextually unusual when the sender
        # has enough history to support an average.
        if (
            history_count >= 3
            and avg_amount > 0
            and transaction["amount"] > avg_amount * 5
        ):
            score += 20
            reasons.append(
                "Amount is unusually high for this sender"
            )
        elif avg_amount == 0 or history_count < 3:
            reasons.append(
                "Sender history is limited; unusual amounts are not strong fraud evidence"
            )

        # Rule 2: Transaction velocity
        if sender_profile.get("recent_velocity", 0) > 10:
            score += 15
            reasons.append(
                "High transaction velocity detected"
            )

        # Rule 3: New beneficiary
        if transaction["receiver_upi_id"] not in sender_profile.get(
            "known_receivers", []
        ):
            score += 10
            reasons.append("New beneficiary detected")

        # Rule 4: Receiver reputation
        if receiver_risk["reputation_status"] == "CONFIRMED_FRAUD_SIGNAL":
            score += 60
            reasons.append(
                "Receiver has confirmed fraud signals"
            )

        elif receiver_risk["reputation_status"] == "SUSPICIOUS":
            score += 40
            reasons.append(
                "Receiver flagged as suspicious"
            )

        # Rule 5: Communication intelligence
        if intelligence.get("status") == "AVAILABLE":

            validated_reports = intelligence.get(
                "validated_reports", 0
            )

            reported_reports = intelligence.get(
                "reported_reports", 0
            )

            if validated_reports > 0:
                score += 50
                reasons.append(
                    f"Communication module found "
                    f"{validated_reports} validated fraud signals"
                )

            elif reported_reports > 0:
                score += 20
                reasons.append(
                    f"Communication module found "
                    f"{reported_reports} unvalidated suspicious reports"
                )

        elif intelligence.get("status") == "UNAVAILABLE":
            reasons.append(
                "Fraud intelligence service unavailable; "
                "receiver reputation could not be fully checked"
            )

        return {
            "score": min(score, 100),
            "reasons": reasons
        }
