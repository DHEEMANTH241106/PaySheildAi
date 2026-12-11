import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib
import os

class ModelService:
    def __init__(self, model_path: str = "backend/ml/transaction/artifacts/rf_model.pkl"):
        self.model_path = model_path
        self.model = None
        self.feature_names = None
        self._load_model()

    def _load_model(self):
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
            feature_names_path = os.path.join(os.path.dirname(self.model_path), 'feature_names.pkl')
            if os.path.exists(feature_names_path):
                self.feature_names = joblib.load(feature_names_path)
        else:
            # For development, if no model, we'll indicate it
            pass

    def predict(self, features: dict):
        if not self.model or not self.feature_names:
            return None

        # Convert dict to DataFrame with feature names
        feature_df = pd.DataFrame([{key: features.get(key, 0) for key in self.feature_names}])

        # Get prediction
        prediction = self.model.predict(feature_df)[0]
        probability = self.model.predict_proba(feature_df)[0][1]

        return {
            "prediction": int(prediction),
            "probability": float(probability),
            "model_loaded": True
        }

    def get_feature_importance(self):
        if self.model and hasattr(self.model, 'feature_importances_'):
            return dict(zip(self.feature_names, self.model.feature_importances_))
        return {}

model_service = ModelService()
