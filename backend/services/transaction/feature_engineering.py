from services.transaction.config import logger


class FeatureEngineeringService:
    def extract_features(self, transaction, sender_profile, receiver_risk, intelligence):
        logger.info("Extracting features for transaction")

        average_amount = float(sender_profile.get("avg_amount") or 0)
        amount = float(transaction["amount"])
        validated_reports = max(
            int(receiver_risk.get("validated_reports") or 0),
            int(intelligence.get("validated_reports") or 0),
            int(intelligence.get("verified_reports") or 0),
        )
        unverified_reports = max(
            int(receiver_risk.get("unverified_reports") or 0),
            int(intelligence.get("unverified_reports") or 0),
        )
        amount_deviation_ratio = (
            min(max(amount / average_amount, 0.05), 40.0)
            if average_amount > 0
            else 1.0
        )
        sender_velocity = int(sender_profile.get("recent_velocity") or 0)

        features = {
            "amount": amount,
            "amount_deviation_ratio": amount_deviation_ratio,
            "sender_velocity": sender_velocity,
            "new_beneficiary": int(
                transaction["receiver_upi_id"]
                not in sender_profile.get("known_receivers", [])
            ),
            "receiver_report_count": validated_reports,
            "validated_reports": validated_reports,
            "unverified_reports": unverified_reports,
            "communication_flag": int(bool(intelligence.get("signals"))),
            "amount_anomaly_flag": int(amount_deviation_ratio >= 5),
            "high_amount_flag": int(amount >= 15000),
            "abnormal_frequency_flag": int(sender_velocity > 10),
            "suspicious_receiver_flag": int(validated_reports > 0),
        }

        return features

