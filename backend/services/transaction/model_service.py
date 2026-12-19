import pandas as pd
import joblib
import json
from pathlib import Path


class ModelService:

    def __init__(self, model_path=None):
        artifact_dir = Path(__file__).resolve().parents[2] / "ml" / "transaction" / "artifacts"
        selected_model_path = artifact_dir / "selected_model.pkl"
        self.model_path = (
            Path(model_path)
            if model_path
            else selected_model_path
            if selected_model_path.exists()
            else artifact_dir / "rf_model.pkl"
        )

        self.model = None
        self.feature_names = None
        self.threshold = 0.5
        self.model_name = self.model_path.stem
        self._load_model()

    def _load_model(self):
        if not self.model_path.exists():
            print(f"WARNING: Model not found at {self.model_path}")
            try:
                from scripts.train_transaction_model import train_and_evaluate
                from scripts.generate_synthetic_transaction_dataset import DEFAULT_OUTPUT
                print("No transaction model found. Training synthetic initial model...")
                train_and_evaluate(DEFAULT_OUTPUT)
                if self.model_path.exists():
                    self._load_model()
            except Exception as error:
                print(f"ERROR automatically training transaction model: {error}")
            return

        try:
            self.model = joblib.load(self.model_path)

            feature_path = self.model_path.parent / "feature_names.pkl"

            if not feature_path.exists():
                raise FileNotFoundError(feature_path)

            self.feature_names = joblib.load(feature_path)

            if len(self.feature_names) != self.model.n_features_in_:
                raise ValueError("Model feature count mismatch")

            metadata_path = self.model_path.parent / "model_metadata.json"
            if self.model_path.name == "selected_model.pkl" and metadata_path.exists():
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                self.threshold = float(metadata["selected_threshold"])
                self.model_name = str(metadata["selected_model"])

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

            probabilities = self.model.predict_proba(feature_df)[0]
            fraud_index = list(self.model.classes_).index(1)
            fraud_probability = float(probabilities[fraud_index])

            return {
                "prediction": int(fraud_probability >= self.threshold),
                "probability": fraud_probability,
                "model_loaded": True,
                "model_name": self.model_name,
                "threshold": self.threshold,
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