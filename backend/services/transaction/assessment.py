
from services.transaction.config import (
    logger,
    RISK_THRESHOLD_LOW,
    RISK_THRESHOLD_MEDIUM
)
from .risk_rules import RiskRuleEngine
from .feature_engineering import FeatureEngineeringService
from .model_service import model_service


class RiskAssessmentService:

    def __init__(self):
        self.rule_engine = RiskRuleEngine()
        self.feature_service = FeatureEngineeringService()
        self.model_service = model_service

    def assess(
        self,
        sender_profile: dict,
        receiver_risk: dict,
        intelligence: dict,
        transaction_data: dict
    ):

        logger.info(
            f"Running hybrid assessment for transaction: "
            f"{transaction_data['transaction_id']}"
        )

        # 1. Rule-based assessment
        rule_result = self.rule_engine.evaluate_rules(
            sender_profile,
            receiver_risk,
            intelligence,
            transaction_data
        )

        features = self.feature_service.extract_features(
            transaction_data,
            sender_profile,
            receiver_risk,
            intelligence
        )

        # 2. ML prediction
        ml_result = self.model_service.predict(features)

        final_score = rule_result["score"]
        reasons = list(rule_result["reasons"])

        method = "RULE_BASED"

        # 3. Hybrid assessment
        if ml_result and ml_result.get("model_loaded"):
            method = "HYBRID"

            ml_prob = ml_result["probability"]

            if ml_prob > 0.7:
                strong_evidence = (
                    intelligence.get("validated_reports", 0) > 0
                    or receiver_risk["reputation_status"] == "CONFIRMED_FRAUD_SIGNAL"
                    or rule_result["score"] >= 50
                )

                if strong_evidence:
                    final_score = max(final_score, int(ml_prob * 100))
                    reasons.append(
                        "Machine learning model detected highly "
                        f"suspicious patterns (confidence: {ml_prob:.2f})"
                    )
                else:
                    weak_evidence = (
                        intelligence.get("unverified_reports", 0) > 0
                        or receiver_risk["reputation_status"] == "SUSPICIOUS"
                        or rule_result["score"] >= 30
                    )
                    ml_score_cap = 59 if weak_evidence else 55
                    final_score = max(final_score, min(int(ml_prob * 100), ml_score_cap))
                    reasons.append(
                        "Machine learning model detected elevated risk "
                        f"(confidence: {ml_prob:.2f}), but evidence is not sufficient for a high-risk classification"
                    )

        final_score = min(final_score, 100)

        # 4. Handle unavailable intelligence
        intelligence_unavailable = (
            intelligence.get("status") != "AVAILABLE"
        )

        if intelligence_unavailable:
            reasons.append(
                "Assessment is incomplete because fraud "
                "intelligence is unavailable"
            )

        # 5. Classify risk
        if final_score <= RISK_THRESHOLD_LOW:
            level = "LOW"
            action = "PROCEED"

        elif final_score <= RISK_THRESHOLD_MEDIUM:
            level = "MEDIUM"
            action = "WARN_AND_VERIFY"

        else:
            level = "HIGH"
            action = "WARN_AND_REVIEW"

        # Missing intelligence means verify externally; it does not by itself
        # prove fraud or turn a genuine low-context transaction into a
        # confirmed-high-risk payment.
        if intelligence_unavailable and level == "LOW":
            action = "WARN_AND_VERIFY"

        # 6. Additional precaution for high transaction velocity
        if sender_profile.get("recent_velocity", 0) > 10:
             if level == "LOW":
                action = "WARN_AND_VERIFY"
                
        return {
            "risk_level": level,
            "risk_score": final_score,
            "reasons": reasons,
            "recommended_action": action,
            "method": method,
            "ml_probability": (
                ml_result["probability"] if ml_result else None
            )
        }