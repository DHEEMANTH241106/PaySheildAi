# PayShield AI — Module Architecture & Working

## Shared Fraud Intelligence Layer
Implemented in [fraud_intelligence.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/services/fraud_intelligence.py), this layer connects Module 01, Module 02, and Module 04 via SQLite (`communication_flags` and `receiver_risk_profiles`):
- **Evidence Lifecycle:** `UNVERIFIED` / `REPORTED` → `VALIDATED` or `REJECTED`.
- **Deduplication:** Indicators are deduplicated per `(analysis_id, indicator_key)` using SHA-256 hashes of normalized `type:value`.
- **Hardening Rule:** `UNVERIFIED` and `REPORTED` indicators are surfaced as review signals (`SUSPICIOUS`) but never add direct confirmed-fraud points or promote a transaction to `HIGH` / `CRITICAL` until `VALIDATED`. `REJECTED` indicators are ignored.

---

## Module 01 — Communication Shield (Fraud Communication Detection)
**Files:** `backend/api/communication.py`, `backend/services/communication/`
1. **NLP Classifier (`message_classifier.py`):** Uses `tfidf_vectorizer.pkl` + `comm_classifier.pkl` (Logistic Regression) to score message text for scam/phishing probability.
2. **URL Detector (`url_detector.py`):** Passively extracts URLs and checks for suspicious patterns (IP hosts, URL shorteners, phishing keywords, HTTP schemes) without fetching or opening external links.
3. **UPI Extractor (`upi_extractor.py`):** Extracts UPI handles and queries `FraudIntelligenceService.lookup_upi_reputation()`.
4. **Risk Analyzer (`risk_analyzer.py`):** Combines NLP, URL, and UPI signals into `risk_score` (`0–100`), `risk_level` (`LOW`, `MEDIUM`, `HIGH`), `message_status`, and `recommended_action`.
5. **Intelligence Submission:** If `risk_level != "LOW"`, submits extracted UPI IDs and URLs as `UNVERIFIED` flags to `communication_flags`.

---

## Module 02 — Pre-Payment Safety Check (Transaction Risk Assessment)
**Files:** `backend/api/transaction.py`, `backend/services/transaction/`
1. **Sender Profile (`sender_profile.py`):**
   - Resolves `sender_id` whether passed as a numeric `User.id` or a UPI ID (matching `User.upi_id`, `User.email`, `Transaction.sender_id`, `tables.PaymentRecord.payer_upi_id`, and `merchant_protection.models.PaymentRecord.sender_id`).
   - Computes `avg_amount`, `recent_velocity` (last 24 hours in UTC), `history_count`, `known_receivers`, and `history_availability` (`AVAILABLE` or `NO_HISTORY`).
2. **Receiver & Intelligence Lookup (`intelligence_adapter.py`):** Queries `ReceiverRiskProfile` and `CommunicationFlag` for `validated_reports` and `unverified_reports`.
3. **Deterministic Rules (`risk_rules.py`):**
   - Separates `sender_score` (amount deviation `> 5x` with `history_count >= 3`, limited-history high-value tiers, velocity `> 10` / `> 15`) from `receiver_score` (new beneficiary `+10`, validated fraud reports `+60` / `+75`).
4. **Feature Engineering & ML (`feature_engineering.py`, `model_service.py`):**
   - Extracts 12 features with `amount_deviation_ratio` clipped to `[0.05, 40.0]` (matching training).
   - Scores with `selected_model.pkl` (`knn`, threshold `0.27`).
5. **Hybrid Assessment (`assessment.py`):**
   - Blends rules and ML without diluting deterministic rules (`max(rule_score, round(0.60 * rule + 0.40 * ml_score))`).
   - Maps score to `LOW` (`0–29`), `MEDIUM` (`30–59`), `HIGH` (`60–84`), `CRITICAL` (`85–100`).
   - Outputs evidence-based `sender_risk_score` and `receiver_risk_score` proportions.

---

## Module 03 — Fake Payment Screenshot Verification
**Files:** `backend/merchant_protection/routes/payments.py`, `backend/merchant_protection/services/guna_ocr_service.py`, `guna_image_security_service.py`, `guna_screenshot_verification_service.py`
1. **Upload Validation (`guna_upload_service.py`):** Rejects unsupported extensions, corrupted headers/images, and oversized files (`400`).
2. **OCR Extraction (`guna_ocr_service.py`):**
   - Preprocesses image (grayscale, dark-mode inversion, upscaling for small images).
   - Runs Tesseract OCR (`--oem 3 --psm 6`) with Otsu threshold fallback and CLAHE + adaptive threshold fallback for camera-captured photos of screens.
   - Extracts `amount`, `receiver_upi_id`, `transaction_id` / `utr`, `timestamp`, `payment_status`, and `sender_upi_id`.
3. **Image Forensics (`guna_image_security_service.py`):**
   - Scans metadata for editing software signatures (`Adobe Photoshop`, `GIMP`, `Canva`, etc.).
   - Computes Error Level Analysis (`ela95_ratio`, `ela95_max_tile`), rectangular patch/box seams, high-frequency noise floor inconsistency, and resolution checks.
   - Produces `image_tampering_risk` (`LOW`, `MEDIUM`, `HIGH`).
4. **Trusted Record & Merchant Consistency (`guna_screenshot_verification_service.py`):**
   - Compares extracted fields against `PaymentRecord` (amount within `₹0.01`, case-insensitive receiver UPI, timestamp within `300s`, payment status) and checks `ScreenshotVerificationRecord` for duplicate `image_sha256` or `transaction_reference`.
   - When `record is None`, checks `order` expected amount/receiver or `Merchant.registered_upi_id` to catch receiver/amount spoofing.
   - Separates `payment_verification_risk` from `image_tampering_risk`, blends with `screenshot_risk_model.pkl` (Random Forest), and assigns `LOW` (`0–29`), `MEDIUM` (`30–59`), `HIGH` (`60–79`), or `CRITICAL` (`80–100`).
   - Always sets `payment_confirmation_status = "UNAVAILABLE"` — a screenshot alone never confirms bank settlement.

---

## Module 04 — Merchant Protection & Dynamic QR
**Files:** `backend/merchant_protection/routes/`, `backend/merchant_protection/services/qr_payment_adapter.py`, `backend/services/communication/payment_message_extractor.py`, `frontend/src/components/UpiQrGenerator.tsx`, `frontend/src/screens/MerchantScreen.tsx`
1. **Merchant Orders & Simulator:** Create orders (`PENDING`, `PAID`, `CANCELLED`), simulate payment outcomes (`SUCCESS`, `PENDING`, `FAILED`, `INCORRECT_AMOUNT`, `INCORRECT_RECEIVER`, `DUPLICATE`, `HIGH_RISK`, `MISSING`), verify payment references, and manage alerts/fraud reports.
2. **Dynamic UPI QR Sessions (`qr_sessions.py`):**
   - Generates `upi://pay?...` URIs requiring only `merchant_upi_id` (with optional `merchant_name`, `amount_paise`, `order_id`, `transaction_reference`, `description`).
   - Default validity: **5 minutes** (configurable `30 sec` to `30 min`), stored in UTC (`created_at`, `expires_at`).
   - Server-side expiry enforcement (`_serialize_qr_status`) prevents device-clock bypass.
   - `match_demo_payment` prevents stale or already-consumed `PaymentRecord`s from auto-completing new QR sessions.
   - **Immediate Post-Payment Expiry:** When confirmed (`MANUAL_DEMO` via **PAYMENT RECEIVED** button, or `NOTIFICATION_MATCH` via opt-in notification extraction), `payment_status` becomes `SUCCESS`, `expires_at` is set to `now`, `expiry_reason` is set to `"PAYMENT_RECEIVED"`, any linked `MerchantOrder` is marked `PAID`, and an audit entry is written to `merchant_qr_session_audit_logs`.
3. **Notification Extraction Prototype:**
   - Because Expo Go cannot run a background Android `NotificationListenerService`, `UpiQrGenerator.tsx` provides an opt-in **Notification monitoring** toggle where users can paste payment-received notifications.
   - `extract_payment_confirmation_message` rejects failed, pending, or outgoing debit messages and verifies received/credited wording, amount, and transaction reference against the active QR session.
