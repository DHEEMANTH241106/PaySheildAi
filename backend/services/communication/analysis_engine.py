import uuid
from typing import Dict, Optional

from backend.services.communication.config import logger
from backend.services.communication.intelligence_adapter import CommunicationIntelligenceAdapter
from backend.services.communication.message_classifier import MessageClassifier
from backend.services.communication.risk_analyzer import RiskAnalyzer
from backend.services.communication.upi_extractor import UPIExtractor
from backend.services.communication.url_detector import URLDetector


class CommunicationAnalysisEngine:
    """
    Central coordinator for Module 1 (Fraud Communication Detection).
    Orchestrates Component A (NLP), Component B (URL), Component C (UPI),
    shared intelligence lookup/submission, and explainable risk scoring.
    """

    def __init__(
        self,
        classifier: Optional[MessageClassifier] = None,
        url_detector: Optional[URLDetector] = None,
        upi_extractor: Optional[UPIExtractor] = None,
        intelligence_adapter: Optional[CommunicationIntelligenceAdapter] = None,
        risk_analyzer: Optional[RiskAnalyzer] = None,
    ):
        self.classifier = classifier or MessageClassifier()
        self.url_detector = url_detector or URLDetector()
        self.upi_extractor = upi_extractor or UPIExtractor()
        self.intelligence_adapter = intelligence_adapter or CommunicationIntelligenceAdapter()
        self.risk_analyzer = risk_analyzer or RiskAnalyzer()

    def analyze_message(self, message: str) -> Dict:
        analysis_id = f"COMM-{uuid.uuid4().hex[:10].upper()}"
        # Privacy: log only metadata (analysis_id and length), never full message content
        logger.info(f"Starting communication analysis_id={analysis_id}, length={len(message)}")

        # Component A: NLP Message Classifier
        ml_result = self.classifier.predict(message)

        # Component B: URL Extraction & Passive Analysis
        url_result = self.url_detector.analyze_message_urls(message)

        # Component C: UPI ID Extraction & Reputation Lookup
        upi_result = self.upi_extractor.extract_and_lookup(
            message, intelligence_adapter=self.intelligence_adapter
        )

        # Explainable Risk Scoring
        risk_result = self.risk_analyzer.analyze(
            message=message,
            ml_result=ml_result,
            url_result=url_result,
            upi_result=upi_result,
        )

        # Submit suspicious indicators to shared intelligence (if applicable)
        suspicious_urls = url_result.get("suspicious_urls", [])
        extracted_upis = upi_result.get("extracted_upi_ids", [])
        intel_status = self.intelligence_adapter.submit_indicators(
            upi_ids=extracted_upis,
            urls=suspicious_urls if suspicious_urls else url_result.get("extracted_urls", []),
            risk_level=risk_result["risk_level"],
            risk_score=risk_result["risk_score"],
            analysis_id=analysis_id,
        )

        logger.info(
            f"Completed communication analysis_id={analysis_id}, "
            f"status={risk_result['message_status']}, risk_level={risk_result['risk_level']}"
        )

        return {
            "analysis_id": analysis_id,
            "message_status": risk_result["message_status"],
            "risk_level": risk_result["risk_level"],
            "risk_score": risk_result["risk_score"],
            "extracted_upi_ids": extracted_upis,
            "extracted_urls": url_result.get("extracted_urls", []),
            "risk_reasons": risk_result["risk_reasons"],
            "recommended_action": risk_result["recommended_action"],
            "fraud_intelligence_status": intel_status,
            "details": {
                "ml_assessment": {
                    "model_loaded": ml_result["model_loaded"],
                    "predicted_category": ml_result["predicted_category"],
                    "suspicious_probability": ml_result["suspicious_probability"],
                    "confidence": ml_result["confidence"],
                    "note": ml_result["assessment_note"],
                },
                "upi_reputations": upi_result.get("upi_reputations", []),
                "url_analyses": url_result.get("url_analyses", []),
            },
        }
