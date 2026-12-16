import os
import re
from typing import Dict, Optional
import joblib

from backend.services.communication.config import (
    DEFAULT_MODEL_PATH,
    DEFAULT_VECTORIZER_PATH,
    logger,
)

URL_PATTERN = re.compile(r"https?://[^\s]+|www\.[^\s]+", re.IGNORECASE)
UPI_PATTERN = re.compile(r"\b[a-zA-Z0-9._-]+@[a-zA-Z0-9]+\b")
CURRENCY_PATTERN = re.compile(r"(?:₹|rs\.?|inr)\s*[\d,]+(?:\.\d+)?", re.IGNORECASE)
NUMBER_PATTERN = re.compile(r"\b\d+(?:,\d+)*(?:\.\d+)?\b")


def preprocess_message(text: str) -> str:
    """
    Normalize message text while preserving structural tokens for URLs,
    UPI IDs, currency amounts, numbers, and suspicious keywords.
    """
    if not text:
        return ""

    processed = text

    def _replace_url(match: re.Match) -> str:
        raw_url = match.group(0).lower()
        tokens = re.sub(r"[^a-z0-9]+", " ", raw_url).strip()
        return f" __URL__ {tokens} "

    def _replace_upi(match: re.Match) -> str:
        raw_upi = match.group(0).lower()
        tokens = re.sub(r"[^a-z0-9]+", " ", raw_upi).strip()
        return f" __UPI_ID__ {tokens} "

    processed = URL_PATTERN.sub(_replace_url, processed)
    processed = UPI_PATTERN.sub(_replace_upi, processed)
    processed = CURRENCY_PATTERN.sub(" __CURRENCY__ ", processed)
    processed = NUMBER_PATTERN.sub(" __NUMBER__ ", processed)

    processed = processed.lower()
    processed = re.sub(r"[^\w\s]", " ", processed)
    processed = re.sub(r"\s+", " ", processed).strip()
    return processed


class MessageClassifier:
    """Component A: TF-IDF + Logistic Regression NLP message classifier."""

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL_PATH,
        vectorizer_path: str = DEFAULT_VECTORIZER_PATH,
    ):
        self.model_path = model_path
        self.vectorizer_path = vectorizer_path
        self.model = None
        self.vectorizer = None
        self.model_loaded = False
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        if os.path.exists(self.model_path) and os.path.exists(self.vectorizer_path):
            try:
                self.model = joblib.load(self.model_path)
                self.vectorizer = joblib.load(self.vectorizer_path)
                self.model_loaded = True
                logger.info("Communication NLP classifier artifacts loaded successfully.")
            except Exception as exc:
                logger.warning(f"Failed to load communication NLP artifacts: {exc}")
                self.model = None
                self.vectorizer = None
                self.model_loaded = False
        else:
            logger.warning(
                "Communication NLP model artifacts not found; falling back to rule-based signals."
            )
            self.model_loaded = False

    def predict(self, message: str) -> Dict:
        """
        Predict suspicious communication category and probability.
        Note: Prediction is an assessment indicator, not proof of fraud.
        """
        if not self.model_loaded or self.model is None or self.vectorizer is None:
            return {
                "model_loaded": False,
                "predicted_category": "UNKNOWN",
                "suspicious_probability": 0.0,
                "confidence": 0.0,
                "is_suspicious_ml": False,
                "category_probabilities": {},
                "assessment_note": "NLP model unavailable; prediction skipped.",
            }

        cleaned = preprocess_message(message)
        if not cleaned:
            return {
                "model_loaded": True,
                "predicted_category": "SAFE",
                "suspicious_probability": 0.0,
                "confidence": 1.0,
                "is_suspicious_ml": False,
                "category_probabilities": {"SAFE": 1.0},
                "assessment_note": "NLP prediction is an assessment indicator, not proof of fraud.",
            }

        features = self.vectorizer.transform([cleaned])
        probs = self.model.predict_proba(features)[0]
        classes = list(self.model.classes_)
        prob_map = {str(cls): round(float(prob), 4) for cls, prob in zip(classes, probs)}

        best_idx = int(probs.argmax())
        predicted_category = str(classes[best_idx])
        confidence = float(probs[best_idx])
        safe_prob = float(prob_map.get("SAFE", 0.0))
        suspicious_prob = round(max(0.0, min(1.0, 1.0 - safe_prob)), 4)

        return {
            "model_loaded": True,
            "predicted_category": predicted_category,
            "suspicious_probability": suspicious_prob,
            "confidence": round(confidence, 4),
            "is_suspicious_ml": suspicious_prob >= 0.5,
            "category_probabilities": prob_map,
            "assessment_note": "NLP prediction is an assessment indicator, not proof of fraud.",
        }
