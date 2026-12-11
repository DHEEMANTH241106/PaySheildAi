# Transaction Fraud Detection Module Documentation

## 1. Module Objective
The Sender & Receiver-Based Transaction Fraud Detection module (Module 2) provides an explainable, pre-payment risk assessment for both Person-to-Person (P2P) and Person-to-Merchant (P2M) UPI transactions. It analyzes both sender history and receiver risk signals before returning a final risk score, risk level, and recommended actions.

## 2. Architecture & Working Principle
The module operates as a hybrid engine combining rule-based baselines with a trained Random Forest model.

```mermaid
graph TD
    A[Transaction Request] --> B[Feature Engineering]
    B --> C[Sender Profiling]
    B --> D[Receiver Profiling]
    B --> E[External Intelligence Adapter]
    C --> F[Rule-Based Engine]
    D --> F
    E --> F
    B --> G[Random Forest Model]
    F --> H[Hybrid Risk Assessment]
    G --> H
    H --> I[Final Assessment Response]
```

## 3. Endpoints & API Usage

### `POST /api/v1/transactions/assess`
Assesses the transaction and returns a detailed risk response.

#### Example Request Body
```json
{
  "transaction_id": "TXN100234",
  "sender_id": "USER045",
  "receiver_upi_id": "receiver012@demo",
  "amount": 25000.0,
  "currency": "INR",
  "transaction_type": "P2P",
  "timestamp": "2026-12-11T15:00:00Z",
  "payment_purpose": "personal"
}
```

#### Example Response Body
```json
{
  "transaction_id": "TXN100234",
  "risk_level": "HIGH",
  "risk_score": 85,
  "reasons": [
    "Amount is unusually high for this sender",
    "Receiver has 2 validated fraud reports",
    "Machine learning model detected highly suspicious patterns (confidence: 0.88)"
  ],
  "recommended_action": "WARN_AND_REVIEW",
  "source_module": "transaction_detection",
  "details": {
    "sender_risk_score": 34.0,
    "receiver_risk_score": 51.0,
    "new_beneficiary": true,
    "intelligence_status": "AVAILABLE",
    "assessment_method": "HYBRID",
    "history_availability": "SUFFICIENT",
    "model_version": "rf-v1"
  }
}
```

### `GET /api/v1/transactions/health`
Health check endpoint returning module operational status.

---
## 4. Local Execution & Testing Commands
```bash
# Run standalone API server
python backend/main.py

# Generate dataset & Train Model
python backend/ml/transaction/generate_dataset.py
python backend/ml/transaction/train_model.py

# Run Tests
pytest tests/transaction/test_api.py -v
```
