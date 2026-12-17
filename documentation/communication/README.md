# Fraud Communication Detection Module (Module 1)

## 1. Module Objective
Module 1 (**Fraud Communication Detection**, owned by Surya) analyzes user-submitted SMS, WhatsApp, or payment-related messages to detect suspicious communication patterns, extract UPI IDs and URLs, query/submit fraud intelligence indicators, and return an explainable risk assessment before a user initiates a UPI payment.

## 2. Architecture
The module uses a hybrid detection pipeline coordinated by `CommunicationAnalysisEngine`:

1. **Component A — NLP Message Classifier** (`backend/services/communication/message_classifier.py`)
   - TF-IDF + Logistic Regression (`scikit-learn`, persisted with `joblib`).
   - Preserves structural tokens (`__URL__`, `__UPI_ID__`, `__CURRENCY__`, `__NUMBER__`) and suspicious keywords.
   - Categories: `SAFE`, `FAKE_CASHBACK`, `LOTTERY_PRIZE_SCAM`, `FAKE_BANK_KYC`, `IMPERSONATION`, `OTP_PIN_REQUEST`, `URGENCY_SOCIAL_ENGINEERING`, `FAKE_CUSTOMER_CARE`.
   - Prediction is treated as an assessment indicator, not proof of fraud.

2. **Component B — Passive URL Detector** (`backend/services/communication/url_detector.py`)
   - Extracts URLs via `r'https?://[^\s]+|www\.[^\s]+'`, deduplicates while preserving order.
   - Inspects characteristics passively (IP-address URLs, URL shorteners, suspicious TLDs, brand impersonation, misleading subdomains, suspicious keywords, malformed URLs).
   - Never opens, fetches, or visits extracted URLs.

3. **Component C — UPI ID Extractor & Reputation Lookup** (`backend/services/communication/upi_extractor.py`)
   - Extracts UPI IDs via `r'\b[a-zA-Z0-9._-]+@[a-zA-Z0-9]+\b(?!\.[a-zA-Z0-9])'` (avoiding standard email addresses), deduplicates case-insensitively while preserving original values.
   - Queries `CommunicationIntelligenceAdapter` for reputation statuses: `CONFIRMED_FLAGGED`, `VALIDATED_REPORTS`, `UNVERIFIED_REPORTS`, `UNKNOWN`.

4. **Explainable Risk Analyzer** (`backend/services/communication/risk_analyzer.py`)
   - Combines deduplicated rule signals, URL analysis, UPI reputation, and bounded ML corroboration.
   - Score bands: `LOW` (0–29), `MEDIUM` (30–59), `HIGH` (60–100).

## 3. API Endpoints

### `POST /api/communication/analyze`
Request:
```json
{
  "message": "Congratulations! You have won ₹5,000 cashback. Pay ₹100 processing fee to reward123@upi. Click https://fake-cashback-example.com to claim."
}
```

### `GET /api/communication/health`
Returns module health status and whether the NLP model artifacts are loaded.

## 4. Setup & Execution Commands
```bash
# Generate synthetic communication dataset & train NLP classifier
python -m backend.ml.communication.generate_dataset
python -m backend.ml.communication.train_model

# Run communication tests
pytest tests/communication/ -v

# Run existing transaction tests
pytest tests/transaction/test_api.py -v

# Start FastAPI server
python backend/main.py
```

## 5. Shared Fraud Intelligence & Transaction Integration Preparation

### Adapter Architecture (`backend/services/communication/intelligence_adapter.py`)
- `BaseCommunicationIntelligenceAdapter`: Abstract interface defining `lookup_upi_reputation(upi_id)` and `submit_indicators(upi_ids, urls, risk_level, risk_score, analysis_id=None)`.
- `MockCommunicationIntelligenceAdapter` (default in local dev/API tests): Local in-memory mock; does not touch `payshield.db`.
- `SharedDBCommunicationIntelligenceAdapter` (activated via `PAYSHIELD_USE_SHARED_DB=true`): Uses Dheemanth's `backend.database.connection.SessionLocal` and `backend.database.tables` (`CommunicationFlag`, `ReceiverRiskProfile`) to persist indicators (`UNVERIFIED` initial status), prevent duplicates, preserve `VALIDATED`/`REJECTED` statuses, and return `UNAVAILABLE` on DB failures.

### Proposed Central Service Contract (`backend/services/fraud_intelligence.py` — Pending Dheemanth Agreement)
Module 1 proposes the following central service interface owned by Dheemanth:
- `get_indicator_status(indicator_type: str, indicator_value: str) -> dict`
- `get_receiver_intelligence(receiver_upi_id: str) -> dict` (returning `status`, `signals`, `validated_reports`, `reported_reports`, `unverified_reports`, `verified_reports`)
- `submit_indicator(indicator_type: str, indicator_value: str, analysis_id: str, risk_score: float, risk_level: str) -> dict`
- `update_indicator_lifecycle(indicator_id: int, new_status: str) -> dict` (`UNVERIFIED`, `REPORTED`, `VALIDATED`, `REJECTED`)

### Observed Central Schema Limitations (`dheemanth-backend`)
1. `CommunicationFlag` (`communication_flags`) does **not** have an `analysis_id` column yet, so multiple indicators from one message cannot be foreign-key linked in SQL without adding `analysis_id` or a dedicated `fraud_indicators` table.
2. `CommunicationFlag` has no `UNIQUE` constraint on `suspicious_upi_id` or `suspicious_url`; deduplication is currently enforced at the adapter query layer.
3. `backend/database/tables.py` originally imported `from database.connection import Base`; updated with a fallback `from backend.database.connection import Base` so root-level `pytest` and `backend/main.py` share a single `Base` metadata instance.

### Karthik's Transaction Module Integration Contract
Inspected `backend/services/transaction/intelligence_adapter.py`, `feature_engineering.py`, and `risk_rules.py`:
- **Existing `IntelligenceAdapter.get_fraud_intelligence(receiver_upi_id)` response structure:**
  ```python
  {
      "status": "AVAILABLE",
      "signals": [],
      "validated_reports": 0,
      "verified_reports": 0,
  }
  ```
- **Where communication-derived intelligence enters Transaction Detection:**
  - `FeatureEngineeringService.extract_features` (`backend/services/transaction/feature_engineering.py`):
    - `validated_reports`: reads `intelligence.get('verified_reports', 0)`
    - `communication_flag`: reads `len(intelligence.get('signals', [])) > 0`
  - `RiskRuleEngine.evaluate_rules` (`backend/services/transaction/risk_rules.py`):
    - Rule 5 checks `intelligence.get('validated_reports', 0) > 0` (+50 risk score and reason `"Receiver has <N> validated fraud reports"`).
- Note the key naming difference in Karthik's module: `feature_engineering.py` reads `verified_reports`, while `risk_rules.py` reads `validated_reports`.

### Exact Database Integration Blockers
1. `backend/database/connection.py` (`engine`, `SessionLocal`, `Base`) and `backend/payshield.db` are not yet present in this repository workspace.
2. Canonical per-indicator column mappings for `communication_flags` and `receiver_risk_profiles` are not yet confirmed.
3. The exact semantics of `evidence_status` and how the central lifecycle (`UNVERIFIED`, `REPORTED`, `VALIDATED`, `REJECTED`) maps to Module 1's reputation statuses (`CONFIRMED_FLAGGED`, `VALIDATED_REPORTS`, `UNVERIFIED_REPORTS`, `UNKNOWN`) and Karthik's `signals` / `validated_reports` / `verified_reports` are awaiting confirmation from Dheemanth.
