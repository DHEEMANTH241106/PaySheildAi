import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import joblib
import os

def train_transaction_model(dataset_path="datasets/transaction/synthetic_transactions.csv", output_dir="backend/ml/transaction/artifacts"):
    os.makedirs(output_dir, exist_ok=True)

    # Load data
    df = pd.read_csv(dataset_path)

    # Prepare features and target
    feature_cols = [
        'amount_deviation_ratio', 'sender_velocity', 'new_beneficiary',
        'receiver_report_count', 'communication_flag'
    ]
    X = df[feature_cols]
    y = df['is_fraud']

    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train model
    print("Training Random Forest model...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        class_weight='balanced'
    )
    model.fit(X_train, y_train)

    # Evaluate
    y_pred = model.predict(X_test)
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # Save model
    model_path = os.path.join(output_dir, 'rf_model.pkl')
    joblib.dump(model, model_path)
    print(f"Model saved to {model_path}")

    # Save feature names
    feature_names_path = os.path.join(output_dir, 'feature_names.pkl')
    joblib.dump(feature_cols, feature_names_path)
    print(f"Feature names saved to {feature_names_path}")

    return model_path

if __name__ == "__main__":
    train_transaction_model()
