from backend.services.transaction.config import logger

class FeatureEngineeringService:
    def extract_features(self, transaction, sender_profile, receiver_risk, intelligence):
        logger.info("Extracting features for transaction")

        features = {
            'amount': transaction['amount'],
            'amount_deviation_ratio': transaction['amount'] / sender_profile['avg_amount'] if sender_profile['avg_amount'] > 0 else 1,
            'sender_velocity': sender_profile['recent_velocity'],
            'new_beneficiary': transaction['receiver_upi_id'] not in sender_profile.get('known_receivers', []),
            'receiver_report_count': receiver_risk.get('fraud_report_count', 0),
            'validated_reports': intelligence.get('verified_reports', 0),
            'communication_flag': len(intelligence.get('signals', [])) > 0
        }

        return features
