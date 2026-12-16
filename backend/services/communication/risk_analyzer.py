import re
from typing import Dict, List

from backend.services.communication.config import (
    RISK_THRESHOLD_LOW,
    RISK_THRESHOLD_MEDIUM,
)

UPFRONT_FEE_PATTERN = re.compile(
    r"\b(?:processing\s+fee|registration\s+fee|verification\s+(?:fee|charge)|"
    r"handling\s+fee|gst\s+fee|pay\s+(?:₹|rs\.?|inr)?\s*\d+.*?\b(?:claim|receive|unlock|prize|reward)|"
    r"send\s+(?:₹|rs\.?|inr)?\s*\d+.*?\b(?:receive|claim|prize|reward))\b",
    re.IGNORECASE,
)

OTP_PIN_PATTERN = re.compile(
    r"\b(?:share\s+(?:your\s+)?(?:6[- ]digit\s+)?otp|enter\s+(?:your\s+)?(?:upi\s+)?pin|"
    r"reply\s+with\s+(?:your\s+)?otp|provide\s+(?:the\s+)?otp|(?:upi\s+pin|mpin)\s+to\s+(?:receive|credit))\b",
    re.IGNORECASE,
)

IMPERSONATION_URGENCY_PATTERN = re.compile(
    r"\b(?:account\s+will\s+be\s+blocked|kyc\s+(?:has\s+)?expired|update\s+(?:your\s+)?kyc|"
    r"complete\s+e-?kyc|debit\s+card.*?(?:deactivated|suspended)|pan\s+card.*?(?:freeze|blocked)|"
    r"calling\s+from\s+(?:sbi|hdfc|icici|rbi|npci)|anydesk|teamviewer|"
    r"legal\s+action\s+within|arrest\s+warrant|electricity\s+will\s+be\s+disconnected)\b",
    re.IGNORECASE,
)

FAKE_REWARD_PATTERN = re.compile(
    r"\b(?:you\s+(?:have\s+)?won|lucky\s+draw\s+winner|bumper\s+prize|"
    r"scratch\s+card.*?(?:claim|cashback)|claim\s+your\s+(?:₹|rs\.?|inr)?\s*[\d,]+\s*(?:cashback|prize|reward))\b",
    re.IGNORECASE,
)


class RiskAnalyzer:
    """
    Combines NLP classifier, URL analysis, UPI reputation, and rule-based
    evidence without double-counting overlapping signals.
    """

    def analyze(
        self,
        message: str,
        ml_result: Dict,
        url_result: Dict,
        upi_result: Dict,
    ) -> Dict:
        score = 0
        reasons: List[str] = []
        triggered_signals = set()

        # 1. Upfront payment / fee request
        if UPFRONT_FEE_PATTERN.search(message):
            score += 35
            triggered_signals.add("UPFRONT_PAYMENT")
            reasons.append("Requests an upfront payment or processing fee")

        # 2. OTP or UPI PIN solicitation
        if OTP_PIN_PATTERN.search(message):
            score += 45
            triggered_signals.add("OTP_PIN_SOLICITATION")
            reasons.append("Requests sensitive OTP, UPI PIN, or MPIN credentials")

        # 3. Bank/authority impersonation or account-block urgency
        if IMPERSONATION_URGENCY_PATTERN.search(message):
            score += 35
            triggered_signals.add("IMPERSONATION_URGENCY")
            reasons.append("Exhibits bank impersonation or urgent account-suspension pressure")

        # 4. Fake reward / lottery / cashback bait
        if FAKE_REWARD_PATTERN.search(message):
            score += 25
            triggered_signals.add("FAKE_REWARD_BAIT")
            reasons.append("Contains unusual reward, lottery, or cashback claim language")

        # 5. URL characteristics (only if URL has suspicious characteristics)
        suspicious_analyses = [
            a for a in url_result.get("url_analyses", []) if a.get("is_suspicious")
        ]
        if suspicious_analyses:
            triggered_signals.add("SUSPICIOUS_URL")
            has_severe_url = any(
                c in ("BRAND_IMPERSONATION", "IP_ADDRESS_URL", "SUSPICIOUS_DOMAIN_SPELLING")
                for a in suspicious_analyses
                for c in a.get("characteristics", [])
            )
            score += 30 if has_severe_url else 20
            reasons.append("URL has suspicious characteristics")
            for analysis in suspicious_analyses:
                for url_reason in analysis.get("reasons", []):
                    if url_reason not in reasons:
                        reasons.append(url_reason)

        # 6. UPI reputation intelligence
        upi_reps = upi_result.get("upi_reputations", [])
        highest_upi_score = 0
        for rep in upi_reps:
            status = rep.get("status", "UNKNOWN")
            upi_id = rep.get("upi_id", "")
            if status == "CONFIRMED_FLAGGED":
                highest_upi_score = max(highest_upi_score, 55)
                triggered_signals.add("FLAGGED_UPI")
                reasons.append(f"UPI ID '{upi_id}' is confirmed flagged in fraud intelligence")
            elif status == "VALIDATED_REPORTS":
                highest_upi_score = max(highest_upi_score, 40)
                triggered_signals.add("VALIDATED_UPI_REPORTS")
                reasons.append(
                    f"UPI ID '{upi_id}' has {rep.get('validated_reports', 0)} validated fraud report(s)"
                )
            elif status == "UNVERIFIED_REPORTS":
                highest_upi_score = max(highest_upi_score, 15)
                triggered_signals.add("UNVERIFIED_UPI_REPORTS")
                reasons.append(f"UPI ID '{upi_id}' has unverified user reports")
        score += highest_upi_score

        # 7. NLP classifier corroboration (bounded to prevent double counting)
        if ml_result.get("model_loaded") and ml_result.get("predicted_category") != "SAFE":
            susp_prob = float(ml_result.get("suspicious_probability", 0.0))
            if susp_prob >= 0.75:
                score += 20
                reasons.append(
                    f"NLP classifier flagged pattern '{ml_result['predicted_category']}' "
                    f"(confidence: {ml_result.get('confidence', 0.0):.2f})"
                )
            elif susp_prob >= 0.50:
                score += 10
                reasons.append(
                    f"NLP classifier detected moderately suspicious pattern "
                    f"'{ml_result['predicted_category']}'"
                )

        # Cap score at 100
        final_score = min(max(int(score), 0), 100)

        if final_score <= RISK_THRESHOLD_LOW:
            risk_level = "LOW"
            message_status = "SAFE"
            recommended_action = "NO_ACTION"
            if not reasons:
                reasons.append("No suspicious communication patterns or risky indicators detected")
        elif final_score <= RISK_THRESHOLD_MEDIUM:
            risk_level = "MEDIUM"
            message_status = "SUSPICIOUS"
            recommended_action = self._choose_action(triggered_signals, upi_result, risk_level)
        else:
            risk_level = "HIGH"
            message_status = "SUSPICIOUS"
            recommended_action = self._choose_action(triggered_signals, upi_result, risk_level)

        return {
            "message_status": message_status,
            "risk_level": risk_level,
            "risk_score": final_score,
            "risk_reasons": reasons,
            "recommended_action": recommended_action,
        }

    @staticmethod
    def _choose_action(triggered_signals: set, upi_result: Dict, risk_level: str) -> str:
        if "UPFRONT_PAYMENT" in triggered_signals or "FLAGGED_UPI" in triggered_signals:
            return "DO_NOT_PAY_AND_VERIFY"
        if "OTP_PIN_SOLICITATION" in triggered_signals or "IMPERSONATION_URGENCY" in triggered_signals:
            return "VERIFY_WITH_OFFICIAL_BANK"
        if "SUSPICIOUS_URL" in triggered_signals:
            return "DO_NOT_OPEN_LINK"
        if upi_result.get("extracted_upi_ids") or risk_level == "MEDIUM":
            return "VERIFY_RECEIVER_BEFORE_PAYMENT"
        return "DO_NOT_PAY_AND_VERIFY"
