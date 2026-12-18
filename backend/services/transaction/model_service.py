import pandas as pd
import joblib
from pathlib import Path


class ModelService:

    def __init__(self, model_path=None):
        self.model_path = (
            Path(model_path)
            if model_path
            else Path(__file__).resolve().parents[2]
            / "ml"
            / "transaction"
            / "artifacts"
            / "rf_model.pkl"
        )

        self.model = None
        self.feature_names = None
        self._load_model()

    def _load_model(self):
        if not self.model_path.exists():
            print(f"WARNING: Model not found at {self.model_path}")
            return

        try:
            self.model = joblib.load(self.model_path)

            feature_path = self.model_path.parent / "feature_names.pkl"

            if not feature_path.exists():
                raise FileNotFoundError(feature_path)

            self.feature_names = joblib.load(feature_path)

            if len(self.feature_names) != self.model.n_features_in_:
                raise ValueError("Model feature count mismatch")

            print("Transaction ML model loaded successfully.")

        except Exception as error:
            self.model = None
            self.feature_names = None
            print(f"ERROR loading transaction model: {error}")

    def predict(self, features: dict):
        if self.model is None or self.feature_names is None:
            return None

        try:
            feature_df = pd.DataFrame([
                {key: features.get(key, 0) for key in self.feature_names}
            ])

            prediction = int(self.model.predict(feature_df)[0])

            probabilities = self.model.predict_proba(feature_df)[0]
            fraud_index = list(self.model.classes_).index(1)

            return {
                "prediction": prediction,
                "probability": float(probabilities[fraud_index]),
                "model_loaded": True
            }

        except Exception as error:
            print(f"Prediction error: {error}")
            return None

    def get_feature_importance(self):
        if (
            self.model is not None
            and hasattr(self.model, "feature_importances_")
            and self.feature_names is not None
        ):
            return dict(zip(
                self.feature_names,
                self.model.feature_importances_
            ))

        return {}


model_service = ModelService()