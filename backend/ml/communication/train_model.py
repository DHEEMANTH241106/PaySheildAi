import os
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

from backend.services.communication.message_classifier import preprocess_message


def train_communication_model(
    dataset_path: str = "backend/ml/communication/dataset/communication_dataset.csv",
    output_dir: str = "backend/ml/communication/artifacts",
):
    """Train TF-IDF + Logistic Regression communication classifier and persist via joblib."""
    os.makedirs(output_dir, exist_ok=True)

    df = pd.read_csv(dataset_path)
    df["cleaned_message"] = df["message"].astype(str).apply(preprocess_message)

    X = df["cleaned_message"]
    y = df["category"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
        token_pattern=r"(?u)\b\w+\b",
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    print("Training Logistic Regression communication classifier...")
    model = LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42,
    )
    model.fit(X_train_vec, y_train)

    y_pred = model.predict(X_test_vec)
    acc = accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average="macro")
    weighted_f1 = f1_score(y_test, y_pred, average="weighted")

    cv_pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    max_features=5000,
                    sublinear_tf=True,
                    token_pattern=r"(?u)\b\w+\b",
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    random_state=42,
                ),
            ),
        ]
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(cv_pipeline, X, y, cv=cv, scoring="f1_macro")

    print(f"\nHeld-out Test Accuracy: {acc:.4f}")
    print(f"Held-out Macro F1:      {macro_f1:.4f}")
    print(f"Held-out Weighted F1:   {weighted_f1:.4f}")
    print(f"5-Fold CV Macro F1:     {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    model_path = os.path.join(output_dir, "comm_classifier.pkl")
    vectorizer_path = os.path.join(output_dir, "tfidf_vectorizer.pkl")

    joblib.dump(model, model_path)
    joblib.dump(vectorizer, vectorizer_path)
    print(f"Model saved to {model_path}")
    print(f"Vectorizer saved to {vectorizer_path}")

    return model_path, vectorizer_path


if __name__ == "__main__":
    train_communication_model()
