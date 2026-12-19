"""Train and evaluate the hybrid screenshot risk classifier (LOW / MEDIUM / HIGH)."""
import argparse
import csv
import json
from pathlib import Path

import cv2
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from merchant_protection.services.guna_image_security_service import analyze_image_security
from merchant_protection.services.guna_ocr_service import extract_payment_data

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BACKEND_DIR / "datasets" / "screenshot_training"
ARTIFACT_DIR = BACKEND_DIR / "ml" / "screenshot" / "artifacts"

CLASS_LABELS = ["LOW", "MEDIUM", "HIGH"]
LABEL_TO_INT = {label: idx for idx, label in enumerate(CLASS_LABELS)}

FEATURE_COLUMNS = [
    "ocr_success",
    "missing_field_count",
    "has_amount",
    "has_receiver",
    "has_reference",
    "has_status",
    "trusted_record_found",
    "amount_mismatch",
    "receiver_mismatch",
    "status_mismatch",
    "trusted_status_failed",
    "trusted_status_pending",
    "ela95_ratio",
    "ela95_max_tile",
    "noise_ratio",
    "box_seams",
    "editing_software_hit",
    "low_resolution",
    "blur_variance",
]


def compute_blur_variance(image_path: Path) -> float:
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return 0.0
    return float(cv2.Laplacian(img, cv2.CV_64F).var())


def extract_hybrid_features_for_row(dataset_dir: Path, row: dict) -> dict:
    img_path = dataset_dir / row["filename"]
    ocr = extract_payment_data(str(img_path))
    fields = (ocr or {}).get("extracted_fields", {})
    missing = (ocr or {}).get("missing_fields", [])
    sec = analyze_image_security(str(img_path))
    metrics = sec.get("metrics", {})

    amount_val = fields.get("amount")
    receiver_val = fields.get("receiver_upi_id")
    ref_val = fields.get("transaction_id")
    status_val = str(fields.get("payment_status") or "").strip().upper()

    trusted_found = row["trusted_exists"] == "true" and bool(ref_val) and ref_val == row["trusted_reference"]
    amount_mismatch = 0
    receiver_mismatch = 0
    status_mismatch = 0
    trusted_failed = 0
    trusted_pending = 0

    if trusted_found:
        t_amt = float(row["trusted_amount"])
        if amount_val is None or abs(float(amount_val) - t_amt) > 0.01:
            amount_mismatch = 1
        if not receiver_val or receiver_val.strip().casefold() != row["trusted_receiver"].strip().casefold():
            receiver_mismatch = 1
        t_status = row["trusted_status"].strip().upper()
        if status_val != t_status:
            status_mismatch = 1
        trusted_failed = int(t_status == "FAILED")
        trusted_pending = int(t_status == "PENDING")

    res_str = str(metrics.get("resolution", "0x0"))
    w, h = (int(x) for x in res_str.split("x")) if "x" in res_str else (0, 0)

    return {
        "ocr_success": int(bool(ocr and ocr.get("success"))),
        "missing_field_count": len(missing),
        "has_amount": int(amount_val is not None),
        "has_receiver": int(bool(receiver_val)),
        "has_reference": int(bool(ref_val)),
        "has_status": int(bool(status_val)),
        "trusted_record_found": int(trusted_found),
        "amount_mismatch": amount_mismatch,
        "receiver_mismatch": receiver_mismatch,
        "status_mismatch": status_mismatch,
        "trusted_status_failed": trusted_failed,
        "trusted_status_pending": trusted_pending,
        "ela95_ratio": float(metrics.get("ela95_ratio", 0.0)),
        "ela95_max_tile": float(metrics.get("ela95_max_tile", 0.0)),
        "noise_ratio": float(metrics.get("noise_ratio", 0.0)),
        "box_seams": int(metrics.get("suspicious_box_corners", 0)),
        "editing_software_hit": int(bool(metrics.get("editing_software_detected"))),
        "low_resolution": int(w < 320 or h < 400),
        "blur_variance": round(compute_blur_variance(img_path), 2),
    }


def train_and_evaluate(dataset_dir: Path = DATASET_DIR, artifact_dir: Path = ARTIFACT_DIR) -> dict:
    manifest_path = dataset_dir / "manifest.csv"
    with manifest_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    records = []
    for row in rows:
        feats = extract_hybrid_features_for_row(dataset_dir, row)
        feats["split"] = row["split"]
        feats["label"] = LABEL_TO_INT[row["risk_category"]]
        records.append(feats)

    df = pd.DataFrame(records)
    train_df = df[df["split"] == "train"]
    val_df = df[df["split"] == "validation"]
    test_df = df[df["split"] == "test"]

    X_train, y_train = train_df[FEATURE_COLUMNS], train_df["label"]
    X_val, y_val = val_df[FEATURE_COLUMNS], val_df["label"]
    X_test, y_test = test_df[FEATURE_COLUMNS], test_df["label"]

    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=150,
            max_depth=6,
            random_state=20261219,
        ),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000, random_state=20261219),
        ),
    }

    best_name = None
    best_model = None
    best_val_f1 = -1.0
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        val_pred = model.predict(X_val)
        val_f1 = float(f1_score(y_val, val_pred, average="macro", zero_division=0))
        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_name = name
            best_model = model

    test_pred = best_model.predict(X_test)
    cm = confusion_matrix(y_test, test_pred, labels=[0, 1, 2]).astype(int).tolist()
    per_class = classification_report(
        y_test,
        test_pred,
        labels=[0, 1, 2],
        target_names=CLASS_LABELS,
        output_dict=True,
        zero_division=0,
    )

    metrics = {
        "selected_model": best_name,
        "validation_macro_f1": round(best_val_f1, 4),
        "test_accuracy": round(float(accuracy_score(y_test, test_pred)), 4),
        "test_precision_macro": round(float(precision_score(y_test, test_pred, average="macro", zero_division=0)), 4),
        "test_recall_macro": round(float(recall_score(y_test, test_pred, average="macro", zero_division=0)), 4),
        "test_f1_macro": round(float(f1_score(y_test, test_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix": cm,
        "class_labels": CLASS_LABELS,
        "per_class": {
            lbl: {
                "precision": round(float(per_class[lbl]["precision"]), 4),
                "recall": round(float(per_class[lbl]["recall"]), 4),
                "f1": round(float(per_class[lbl]["f1-score"]), 4),
                "support": int(per_class[lbl]["support"]),
            }
            for lbl in CLASS_LABELS
        },
        "split_counts": {
            "train": int(len(train_df)),
            "validation": int(len(val_df)),
            "test": int(len(test_df)),
        },
        "data_source": "Synthetic demonstration screenshots only; not real-world payment evidence.",
    }

    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, artifact_dir / "screenshot_risk_model.pkl")
    joblib.dump(FEATURE_COLUMNS, artifact_dir / "feature_names.pkl")
    (artifact_dir / "evaluation_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (artifact_dir / "model_metadata.json").write_text(
        json.dumps(
            {
                "selected_model": best_name,
                "class_labels": CLASS_LABELS,
                "feature_names": FEATURE_COLUMNS,
                "data_source": metrics["data_source"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=DATASET_DIR)
    parser.add_argument("--artifact-dir", type=Path, default=ARTIFACT_DIR)
    args = parser.parse_args()
    metrics = train_and_evaluate(args.dataset_dir, args.artifact_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
