from backend.services.transaction.config import logger, RISK_THRESHOLD_LOW, RISK_THRESHOLD_MEDIUM
from .risk_rules import RiskRuleEngine
from .feature_engineering import FeatureEngineeringService
from .model_service import model_service

class RiskAssessmentService:
    def __init__(self):
        self.rule_engine = RiskRuleEngine()
        self.feature_service = FeatureEngineeringService()
        self.model_service = model_service

    def assess(self, sender_profile: dict, receiver_risk: dict, intelligence: dict, transaction_data: dict) -> dict:
        logger.info(f"Running hybrid assessment for transaction: {transaction_data['transaction_id']}")

        # 1. Rule-based evaluation
        rule_result = self.rule_engine.evaluate_rules(sender_profile, receiver_risk, intelligence, transaction_data)

        # 2. ML model prediction
        features = self.feature_service.extract_features(transaction_data, sender_profile, receiver_risk, intelligence)
        ml_result = self.model_service.predict(features)

        # 3. Combine results
        reasons = rule_result['reasons']

        # Base score from rules
        final_score = rule_result['score']
        method = "RULE_BASED"

        # Boost score if ML model is highly confident in fraud
        if ml_result and ml_result.get('model_loaded'):
            method = "HYBRID"
            ml_prob = ml_result['probability']
            # If ML probability is very high, ensure score reflects it
            if ml_prob > 0.7:
                final_score = max(final_score, int(ml_prob * 100))
                if "Machine learning model detected highly suspicious patterns" not in reasons:
                    reasons.append(f"Machine learning model detected highly suspicious patterns (confidence: {ml_prob:.2f})")

        # Cap score
        final_score = min(final_score, 100)

        # Determine level
        if final_score <= RISK_THRESHOLD_LOW:
            level = "LOW"
            action = "PROCEED"
        elif final_score <= RISK_THRESHOLD_MEDIUM:
            level = "MEDIUM"
            action = "WARN_AND_VERIFY"
        else:
            level = "HIGH"
            action = "WARN_AND_REVIEW"

        return {
            "risk_level": level,
            "risk_score": final_score,
            "reasons": reasons,
            "recommended_action": action,
            "method": method,
            "ml_probability": ml_result['probability'] if ml_result else None
        }
