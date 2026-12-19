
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
        sender_score = 0
        receiver_score = 0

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
            sender_score += 20
            reasons.append(
                "Amount is unusually high for this sender"
            )
        elif avg_amount == 0 or history_count < 3:
            reasons.append(
                "Sender history is limited; unusual amounts are not strong fraud evidence"
            )
        if history_count < 3:
            if transaction["amount"] >= 500000:
                sender_score += 25
                reasons.append("Very high-value transaction with limited sender history")
            elif transaction["amount"] >= 100000:
                sender_score += 15
                reasons.append("High-value transaction with limited sender history")
            elif transaction["amount"] >= 50000:
                sender_score += 8
                reasons.append("Elevated transaction amount with limited sender history")

        # Rule 2: Transaction velocity
        recent_velocity = sender_profile.get("recent_velocity", 0)
        if recent_velocity > 15:
            sender_score += 30
            reasons.append(
                "Severe transaction velocity burst detected"
            )
        elif recent_velocity > 10:
            sender_score += 15
            reasons.append(
                "High transaction velocity detected"
            )

        # Rule 3: New beneficiary
        known_receivers = {
            r.strip().lower() for r in sender_profile.get("known_receivers", [])
        }
        if transaction["receiver_upi_id"].strip().lower() not in known_receivers:
            receiver_score += 10
            reasons.append("New beneficiary detected")

        # Rule 4: Only validated evidence contributes direct risk points.
        validated_reports = max(
            int(receiver_risk.get("validated_reports", 0)),
            int(intelligence.get("validated_reports", 0)),
            int(receiver_risk.get("reputation_status") == "CONFIRMED_FRAUD_SIGNAL"),
        )
        if validated_reports:
            receiver_score += 60
            if validated_reports >= 2:
                receiver_score += 15
            if intelligence.get("validated_reports", 0) > 0:
                reasons.append(
                    f"Communication module found "
                    f"{intelligence['validated_reports']} validated fraud signals"
                )
            else:
                reasons.append("Receiver has confirmed fraud signals")

        # REPORTED and UNVERIFIED evidence are treated identically: neither
        # contributes direct rule-score points before validation.
        if intelligence.get("status") == "UNAVAILABLE":
            reasons.append(
                "Fraud intelligence service unavailable; "
                "receiver reputation could not be fully checked"
            )

        total_score = min(sender_score + receiver_score, 100)
        return {
            "score": total_score,
            "sender_score": min(sender_score, 100),
            "receiver_score": min(receiver_score, 100),
            "reasons": reasons,
        }
