# PayShield AI — Documentation

## Overview
**PayShield AI** is an AI-powered UPI fraud detection and merchant protection security layer built with **React Native (Expo)**, **FastAPI**, **SQLite / SQLAlchemy**, **scikit-learn**, and **OpenCV + Tesseract OCR**.

> **Prototype Disclaimer:** PayShield AI is a demonstration and security-research prototype. It does not connect to live NPCI/UPI rails or bank settlement APIs. Simulated payments, dynamic QR confirmations, and screenshot checks are demonstration workflows and do not establish actual bank settlement.

---

## Problem Statement
UPI users and small merchants face four recurring fraud vectors:
1. **Social Engineering & Phishing Messages:** Fraudulent SMS/WhatsApp messages containing malicious links, urgency lures, and scammer UPI IDs.
2. **Pre-Payment Blindness:** Users transfer money to unfamiliar or previously reported UPI IDs without behavioral or reputation context.
3. **Fake Payment Screenshots:** Scammers show edited or reused payment confirmation screenshots to merchants without completing settlement.
4. **Static / Reusable Merchant QRs:** Static QRs lack session expiration, amount/order binding, and automated post-payment invalidation.

---

## Solution & Innovation
PayShield AI combines four integrated modules over a **Shared Fraud Intelligence** layer (`CommunicationFlag`, `ReceiverRiskProfile`, `FraudIntelligenceService`):

| Module | Purpose | Key Innovation |
| --- | --- | --- |
| **01. Communication Shield** | Analyzes SMS/WhatsApp text for phishing, urgency, URLs, and UPI IDs | Hybrid TF-IDF + Logistic Regression NLP classifier, passive URL heuristics, and automatic `UNVERIFIED` indicator submission to shared intelligence |
| **02. Pre-Payment Safety Check** | Assesses transaction risk before payment | Resolves both numeric user IDs and UPI sender IDs (`Transaction` + `PaymentRecord`), separates sender vs. receiver evidence, and blends deterministic rules with KNN ML probabilities |
| **03. Fake Payment Screenshot Verification** | Verifies payment screenshots against server-side records & forensics | Separates **Payment Verification Risk** (OCR + trusted record comparison + duplicate reference detection) from **Image Tampering Risk** (ELA, box-seam detection, noise floor, editor metadata) + trained Random Forest hybrid classifier |
| **04. Merchant Protection & Dynamic QR** | Manages orders, simulated payments, alerts, and expiring dynamic UPI QRs | Server-side UTC QR validity & expiry, immediate invalidation upon `SUCCESS` (`PAYMENT_RECEIVED`), audit logging (`QrSessionAuditLog`), manual demo confirmation, and opt-in notification-message matching |

---

## Architecture
- **Frontend:** `frontend/` — React Native Expo (`App.tsx`, `src/screens/AnalysisScreens.tsx`, `src/screens/MerchantScreen.tsx`, `src/components/UpiQrGenerator.tsx`, `src/services/api.ts`)
- **Backend:** `backend/` — FastAPI (`main.py`), Core APIs (`api/communication.py`, `api/transaction.py`), Shared Intelligence (`services/fraud_intelligence.py`), Merchant Protection (`merchant_protection/`)
- **Database:** SQLite (`backend/payshield.db`) managed via SQLAlchemy (`backend/database/connection.py`, `backend/database/tables.py`, `backend/merchant_protection/models.py`)
- **ML Artifacts:**
  - Communication NLP: `backend/ml/communication/artifacts/`
  - Transaction Risk: `backend/ml/transaction/artifacts/`
  - Screenshot Risk: `backend/ml/screenshot/artifacts/`

---

## Documentation Navigation
- [MODULES.md](MODULES.md) — Detailed working of all four fraud detection modules and Shared Fraud Intelligence
- [API_CONTRACTS.md](API_CONTRACTS.md) — REST API endpoints, headers, request payloads, and response schemas
- [ML_EVALUATION.md](ML_EVALUATION.md) — Algorithms, synthetic datasets, feature engineering, model selection, and evaluation metrics
- [TESTING.md](TESTING.md) — Automated test suites, batch validation, sample test data, and run commands
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) — Core and Merchant Protection database tables
- [FINAL_API_CONTRACTS.md](FINAL_API_CONTRACTS.md) — Extended API contract reference
