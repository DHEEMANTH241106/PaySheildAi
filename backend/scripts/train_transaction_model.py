"""Compare transaction classifiers using train/validation/test splits."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import (
    AdaBoostClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC

from scripts.generate_synthetic_transaction_dataset import (
    DEFAULT_OUTPUT,
    FEATURE_COLUMNS,
    generate_records,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = BACKEND_DIR / "ml" / "transaction" / "artifacts"
DEFAULT_METRICS = ARTIFACT_DIR / "evaluation_metrics.json"
DEFAULT_METADATA = ARTIFACT_DIR / "model_metadata.json"
DEFAULT_MODEL = ARTIFACT_DIR / "selected_model.pkl"
MAX_VALIDATION_FALSE_POSITIVE_RATE = 0.05


def metric_result(actual, predicted) -> dict:
    matrix = confusion_matrix(actual, predicted, labels=[0, 1])
    true_negative, false_positive, false_negative, true_positive = matrix.ravel()
    false_positive_rate = (
        float(false_positive / (false_positive + true_negative))
        if false_positive + true_negative
        else 0.0
    )
    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "precision": float(precision_score(actual, predicted, zero_division=0)),
        "recall": float(recall_score(actual, predicted, zero_division=0)),
        "f1": float(f1_score(actual, predicted, zero_division=0)),
        "false_positive_rate": false_positive_rate,
        "confusion_matrix": matrix.astype(int).tolist(),
    }


def choose_threshold(actual, probabilities) -> tuple[float, dict]:
    candidates = []
    for threshold in np.arange(0.05, 0.951, 0.01):
        metrics = metric_result(actual, probabilities >= threshold)
        candidates.append((float(threshold), metrics))

    constrained = [
        item
        for item in candidates
        if item[1]["false_positive_rate"] <= MAX_VALIDATION_FALSE_POSITIVE_RATE
    ]
    if constrained:
        return max(
            constrained,
            key=lambda item: (
                item[1]["recall"],
                item[1]["f1"],
                -item[1]["false_positive_rate"],
            ),
        )

    return max(
        candidates,
        key=lambda item: (
            item[1]["f1"] - 0.5 * item[1]["false_positive_rate"],
            item[1]["recall"],
        ),
    )


def candidate_models(seed: int, positive_weight: float) -> tuple[dict, list[str]]:
    models = {
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(
                max_iter=1500,
                class_weight="balanced",
                random_state=seed,
            ),
        ),
        "decision_tree": DecisionTreeClassifier(
            max_depth=7,
            min_samples_leaf=12,
            class_weight="balanced",
            random_state=seed,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=180,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=seed,
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=120,
            learning_rate=0.06,
            max_depth=2,
            random_state=seed,
        ),
        "extra_trees": ExtraTreesClassifier(
            n_estimators=180,
            min_samples_leaf=4,
            class_weight="balanced",
            n_jobs=-1,
            random_state=seed,
        ),
        "ada_boost": AdaBoostClassifier(
            n_estimators=140,
            learning_rate=0.05,
            random_state=seed,
        ),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_iter=140,
            learning_rate=0.06,
            max_leaf_nodes=31,
            random_state=seed,
        ),
        "knn": make_pipeline(
            StandardScaler(),
            KNeighborsClassifier(n_neighbors=31, weights="distance"),
        ),
        "gaussian_nb": make_pipeline(
            StandardScaler(),
            GaussianNB(),
        ),
        "rbf_svm": make_pipeline(
            StandardScaler(),
            SVC(
                C=2.0,
                probability=True,
                class_weight="balanced",
                random_state=seed,
            ),
        ),
    }
    skipped = []
    try:
        from xgboost import XGBClassifier

        models["xgboost"] = XGBClassifier(
            n_estimators=140,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            scale_pos_weight=positive_weight,
            eval_metric="logloss",
            n_jobs=1,
            random_state=seed,
        )
    except ImportError:
        skipped.append("xgboost: package is not installed")
    return models, skipped


def positive_class_probabilities(model, features) -> np.ndarray:
    probabilities = model.predict_proba(features)
    class_index = list(model.classes_).index(1)
    return probabilities[:, class_index]


def train_and_evaluate(dataset_path: Path) -> dict:
    if not dataset_path.exists():
        dataset_path.parent.mkdir(parents=True, exist_ok=True)
        generate_records().to_csv(dataset_path, index=False)

    dataset = pd.read_csv(dataset_path)
    required_columns = set(FEATURE_COLUMNS + ["fraud_label"])
    missing_columns = required_columns - set(dataset.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing_columns)}")
    if dataset["fraud_label"].nunique() != 2:
        raise ValueError("Training data must include both genuine and fraud-labelled examples.")

    features = dataset[FEATURE_COLUMNS].astype(float)
    labels = dataset["fraud_label"].astype(int)
    train_validation_x, test_x, train_validation_y, test_y = train_test_split(
        features,
        labels,
        test_size=0.20,
        random_state=42,
        stratify=labels,
    )
    train_x, validation_x, train_y, validation_y = train_test_split(
        train_validation_x,
        train_validation_y,
        test_size=0.25,
        random_state=43,
        stratify=train_validation_y,
    )

    positive_weight = float((train_y == 0).sum() / max((train_y == 1).sum(), 1))
    models, skipped_models = candidate_models(seed=44, positive_weight=positive_weight)
    validation_results = {}
    test_results = {}
    fitted_models = {}

    for model_name, model in models.items():
        model.fit(train_x, train_y)
        fitted_models[model_name] = model
        validation_probabilities = positive_class_probabilities(model, validation_x)
        threshold, validation_metrics = choose_threshold(validation_y, validation_probabilities)
        validation_results[model_name] = {
            "threshold": threshold,
            **validation_metrics,
        }
        test_probabilities = positive_class_probabilities(model, test_x)
        test_results[model_name] = metric_result(test_y, test_probabilities >= threshold)

    eligible = [
        name
        for name, result in validation_results.items()
        if result["false_positive_rate"] <= MAX_VALIDATION_FALSE_POSITIVE_RATE
    ]
    selection_pool = eligible or list(validation_results)
    selected_name = max(
        selection_pool,
        key=lambda name: (
            validation_results[name]["recall"]
            if eligible
            else validation_results[name]["f1"] - 0.5 * validation_results[name]["false_positive_rate"],
            validation_results[name]["f1"],
            -validation_results[name]["false_positive_rate"],
        ),
    )
    selected_threshold = validation_results[selected_name]["threshold"]

    selected_model = clone(models[selected_name])
    selected_model.fit(train_validation_x, train_validation_y)
    selected_test_metrics = metric_result(
        test_y,
        positive_class_probabilities(selected_model, test_x) >= selected_threshold,
    )

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(selected_model, DEFAULT_MODEL)
    joblib.dump(FEATURE_COLUMNS, ARTIFACT_DIR / "feature_names.pkl")

    evaluation = {
        "data_source": "Synthetic demonstration data only; not real-world UPI fraud evidence.",
        "rows": int(len(dataset)),
        "label_counts": {str(key): int(value) for key, value in labels.value_counts().sort_index().items()},
        "split_rows": {
            "train": int(len(train_x)),
            "validation": int(len(validation_x)),
            "test": int(len(test_x)),
        },
        "selection_policy": (
            "Choose on validation by highest recall subject to false-positive rate <= "
            f"{MAX_VALIDATION_FALSE_POSITIVE_RATE:.0%}; tie-break by F1 then lower false-positive rate. "
            "If no model meets the constraint, use F1 - 0.5 * false-positive rate."
        ),
        "validation": validation_results,
        "test": test_results,
        "selected_model": selected_name,
        "selected_threshold": selected_threshold,
        "selected_model_refit_test_metrics": selected_test_metrics,
        "skipped_models": skipped_models,
    }
    metadata = {
        "selected_model": selected_name,
        "selected_threshold": selected_threshold,
        "model_version": "synthetic-demo-v1",
        "feature_names": FEATURE_COLUMNS,
        "data_source": evaluation["data_source"],
        "evaluation_file": str(DEFAULT_METRICS.name),
    }
    DEFAULT_METRICS.write_text(json.dumps(evaluation, indent=2), encoding="utf-8")
    DEFAULT_METADATA.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = train_and_evaluate(args.dataset)
    print(f"Selected model: {result['selected_model']}")
    print(f"Validation-selected threshold: {result['selected_threshold']:.3f}")
    print("Candidate held-out test metrics:")
    for name, metrics in result["test"].items():
        print(
            f"  {name}: accuracy={metrics['accuracy']:.3f}, "
            f"precision={metrics['precision']:.3f}, recall={metrics['recall']:.3f}, "
            f"f1={metrics['f1']:.3f}, fpr={metrics['false_positive_rate']:.3f}, "
            f"confusion_matrix={metrics['confusion_matrix']}"
        )
    selected_metrics = result["selected_model_refit_test_metrics"]
    print("Selected refit model held-out test metrics:")
    print(
        f"  accuracy={selected_metrics['accuracy']:.3f}, "
        f"precision={selected_metrics['precision']:.3f}, "
        f"recall={selected_metrics['recall']:.3f}, "
        f"f1={selected_metrics['f1']:.3f}, "
        f"fpr={selected_metrics['false_positive_rate']:.3f}, "
        f"confusion_matrix={selected_metrics['confusion_matrix']}"
    )
    print(f"Selected model metadata: {DEFAULT_METADATA}")
    print("Metrics are synthetic-demo evaluation only, not real-world performance.")


if __name__ == "__main__":
    main()
