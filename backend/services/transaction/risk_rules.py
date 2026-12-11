from backend.services.transaction.config import logger

class RiskRuleEngine:
    def evaluate_rules(self, sender_profile, receiver_risk, intelligence, transaction):
        logger.info("Evaluating risk rules")
        reasons = []
        score = 0

        # Rule 1: Amount deviation
        if transaction['amount'] > sender_profile['avg_amount'] * 5:
            score += 30
            reasons.append("Amount is unusually high for this sender")

        # Rule 2: Velocity
        if sender_profile['recent_velocity'] > 10:
            score += 20
            reasons.append("High transaction velocity detected")

        # Rule 3: New beneficiary
        if transaction['receiver_upi_id'] not in sender_profile.get('known_receivers', []):
            score += 15
            reasons.append("New beneficiary detected")

        # Rule 4: Receiver reputation
        if receiver_risk['reputation_status'] == 'CONFIRMED_FRAUD_SIGNAL':
            score += 60
            reasons.append("Receiver has confirmed fraud signals")
        elif receiver_risk['reputation_status'] == 'SUSPICIOUS':
            score += 40
            reasons.append("Receiver flagged as suspicious")

        # Rule 5: Intelligence signals
        if intelligence.get('validated_reports', 0) > 0:
            score += 50
            reasons.append(f"Receiver has {intelligence['validated_reports']} validated fraud reports")

        return {
            'score': min(score, 100),
            'reasons': reasons
        }
