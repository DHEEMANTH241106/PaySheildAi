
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
        sender_rule_score = float(rule_result.get("sender_score", 0))
        receiver_rule_score = float(rule_result.get("receiver_score", 0))
        reasons = list(rule_result["reasons"])

        method = "RULE_BASED"
        validated_reports = max(
            int(receiver_risk.get("validated_reports", 0)),
            int(intelligence.get("validated_reports", 0)),
            int(receiver_risk.get("reputation_status") == "CONFIRMED_FRAUD_SIGNAL"),
        )

        # 3. Hybrid assessment
        if ml_result and ml_result.get("model_loaded"):
            method = "HYBRID"
            ml_prob = ml_result["probability"]
            ml_score = int(ml_prob * 100)
            # Rules and ML are combined transparently; ML can elevate risk
            # without diluting already-triggered deterministic rules.
            blended_score = min(
                100,
                round(final_score * 0.60 + ml_score * 0.40),
            )
            final_score = max(final_score, blended_score)
            if validated_reports > 0:
                final_score = max(final_score, 70)
                if validated_reports >= 2 or (ml_prob >= 0.70 and rule_result["score"] >= 70):
                    final_score = max(final_score, 85)
            elif (
                sender_profile.get("recent_velocity", 0) > 15
                and rule_result["score"] >= 50
            ):
                final_score = max(final_score, 85)
            elif (
                intelligence.get("unverified_reports", 0) > 0
                and transaction_data["amount"] >= 15000
                and final_score < 30
            ):
                final_score = 30
            reasons.append(
                f"ML fraud probability: {ml_prob:.3f}; combined rule/ML risk score: {final_score}"
            )

        final_score = min(final_score, 100)

        # Compute evidence-based sender and receiver risk scores rather than fixed percentages.
        total_rule_score = sender_rule_score + receiver_rule_score
        if total_rule_score > 0:
            sender_risk_score = round(final_score * (sender_rule_score / total_rule_score), 2)
            receiver_risk_score = round(final_score * (receiver_rule_score / total_rule_score), 2)
        else:
            sender_risk_score = 0.0
            receiver_risk_score = float(final_score) if validated_reports > 0 else 0.0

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

        if final_score >= 85:
            level = "CRITICAL"
            action = "BLOCK_AND_REVIEW"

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
            "sender_risk_score": sender_risk_score,
            "receiver_risk_score": receiver_risk_score,
            "reasons": reasons,
            "recommended_action": action,
            "method": method,
            "fraud_prediction": (
                bool(ml_result["prediction"])
                if ml_result and ml_result.get("prediction") is not None
                else None
            ),
            "ml_probability": (
                ml_result["probability"] if ml_result else None
            ),
            "model_name": (
                ml_result.get("model_name")
                if ml_result
                else None
            ),
        }