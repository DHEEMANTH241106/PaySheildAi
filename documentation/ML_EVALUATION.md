# PayShield AI — Machine Learning Evaluation Report

> **Important Note:** All ML models in this repository are trained and evaluated on **synthetic demonstration datasets**. Synthetic-data metrics validate pipeline behavior and relative risk differentiation; they do **not** represent real-world production UPI fraud detection performance.

---

## 1. Module 01 — Communication NLP Classifier
- **Algorithm:** TF-IDF Vectorizer + Logistic Regression (`backend/ml/communication/artifacts/tfidf_vectorizer.pkl`, `comm_classifier.pkl`).
- **Role:** Predicts suspicious probability for SMS/WhatsApp message text, combined with passive URL inspection and UPI reputation lookup in `services/communication/risk_analyzer.py`.

---

## 2. Module 02 — Transaction Risk Classifier
- **Dataset Generator:** [generate_synthetic_transaction_dataset.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/scripts/generate_synthetic_transaction_dataset.py)
  - **Rows:** `10,000` (`9,309` genuine `0`, `691` fraud `1`)
  - **Splits:** `6,000` train / `2,000` validation / `2,000` test
  - **Features (12):** `amount`, `amount_deviation_ratio` (clipped `[0.05, 40]`), `sender_velocity`, `new_beneficiary`, `receiver_report_count`, `validated_reports`, `unverified_reports`, `communication_flag`, `amount_anomaly_flag`, `high_amount_flag`, `abnormal_frequency_flag`, `suspicious_receiver_flag`.
- **Training & Selection Script:** [train_transaction_model.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/scripts/train_transaction_model.py)
  - **Selection Policy:** Highest validation recall subject to `false_positive_rate <= 5%` (tie-break by F1, then lower FPR).
  - **Selected Model:** `knn` (`StandardScaler` + `KNeighborsClassifier(n_neighbors=31, weights="distance")`), selected threshold `0.27`.
  - **Validation Metrics (`knn`):** Accuracy `0.911`, Precision `0.3592`, Recall `0.3696`, F1 `0.3643`, FPR `0.0489`, Confusion Matrix `[[1771, 91], [87, 51]]`.
  - **Test Metrics (`knn`, refit):** Accuracy `0.922`, Precision `0.4274`, Recall `0.3841`, F1 `0.4046`, FPR `0.0381`, Confusion Matrix `[[1791, 71], [85, 53]]`.
  - *(Comparison candidates evaluated: `logistic_regression`, `decision_tree`, `random_forest`, `gradient_boosting`, `extra_trees`, `ada_boost`, `hist_gradient_boosting`, `knn`, `gaussian_nb`, `rbf_svm`; `xgboost` skipped as not installed.)*
- **Source:** [evaluation_metrics.json (transaction)](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/ml/transaction/artifacts/evaluation_metrics.json).

---

## 3. Module 03 — Screenshot Risk Classifier
- **Dataset Generator:** [generate_screenshot_training_dataset.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/scripts/generate_screenshot_training_dataset.py)
  - **Total Samples:** `165` synthetic screenshots across leak-free splits (distinct merchant UPI IDs, amounts, and reference prefixes per split):
    - **Train:** `90` (`30 LOW`, `30 MEDIUM`, `30 HIGH`)
    - **Validation:** `30` (`10 LOW`, `10 MEDIUM`, `10 HIGH`)
    - **Test:** `45` (`15 LOW`, `15 MEDIUM`, `15 HIGH`)
  - **Class Definitions:**
    - `LOW`: Genuine consistent payment receipts matching trusted records.
    - `MEDIUM`: Missing transaction reference, blurry/low-resolution receipts, unmatched references, pending payments.
    - `HIGH`: Manipulated amount, manipulated receiver UPI ID, failed record spoofed as success, visually tampered patch overlay + editing software metadata.
- **Hybrid Features (19):** `ocr_success`, `missing_field_count`, `has_amount`, `has_receiver`, `has_reference`, `has_status`, `trusted_record_found`, `amount_mismatch`, `receiver_mismatch`, `status_mismatch`, `trusted_status_failed`, `trusted_status_pending`, `ela95_ratio`, `ela95_max_tile`, `noise_ratio`, `box_seams`, `editing_software_hit`, `low_resolution`, `blur_variance`.
- **Training & Evaluation Script:** [train_screenshot_model.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/scripts/train_screenshot_model.py)
  - **Candidates Compared:** `RandomForestClassifier(n_estimators=150, max_depth=6)` vs. `StandardScaler + LogisticRegression`.
  - **Selected Model:** `random_forest` (`validation_macro_f1 = 0.9327`).
  - **Held-Out Test Metrics (`45` samples):**
    - **Test Accuracy:** `0.80` (`80.0%`)
    - **Macro Precision:** `0.8167` | **Macro Recall:** `0.80` | **Macro F1:** `0.7943`
    - **Per-Class Performance:**
      - `LOW` (15): Precision `1.0000`, Recall `1.0000`, F1 `1.0000`
      - `MEDIUM` (15): Precision `0.8000`, Recall `0.5333`, F1 `0.6400`
      - `HIGH` (15): Precision `0.6500`, Recall `0.8667`, F1 `0.7429`
    - **Confusion Matrix (`[LOW, MEDIUM, HIGH]`):**
      ```
      [[15,  0,  0],
       [ 0,  8,  7],
       [ 0,  2, 13]]
      ```
- **Source:** [evaluation_metrics.json (screenshot)](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/ml/screenshot/artifacts/evaluation_metrics.json).
