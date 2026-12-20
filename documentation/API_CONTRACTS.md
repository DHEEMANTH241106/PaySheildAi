# PayShield AI — API Contracts

Base URL (local development): `http://localhost:8000` (or `http://<LAN-IP>:8000` for mobile Expo Go).
Merchant Protection endpoints require header: `X-Merchant-ID: <merchant_id>`.

---

## Health & Static Endpoints
- `GET /` → `{"message": "Welcome to PayShield AI", "status": "Backend Running"}`
- `GET /health` → `{"status": "healthy", "project": "PayShield AI"}`
- `GET /merchant` → Serves Merchant Protection web dashboard (`backend/merchant_protection/static/index.html`)

---

## Module 01 — Communication Shield

### `POST /api/communication/analyze`
Analyze SMS/WhatsApp message text for fraud indicators.
- **Request:**
```json
{
  "message": "URGENT: Your KYC is blocked today. Click http://verify-kyc-alert.example.com and pay Rs 100 to kyc-helpdesk@upi."
}
```
- **Response (`200 OK`):**
```json
{
  "analysis_id": "COMM-...",
  "message_status": "SUSPICIOUS",
  "risk_level": "HIGH",
  "risk_score": 75,
  "extracted_upi_ids": ["kyc-helpdesk@upi"],
  "extracted_urls": ["http://verify-kyc-alert.example.com"],
  "risk_reasons": ["..."],
  "recommended_action": "...",
  "fraud_intelligence_status": "INDICATOR_SUBMITTED",
  "details": {
    "ml_assessment": { "model_loaded": true, "predicted_category": "...", "suspicious_probability": 0.91 },
    "upi_reputations": [],
    "url_analyses": []
  }
}
```
- `GET /api/communication/health` → Module health & NLP model load status.

---

## Module 02 — Pre-Payment Safety Check

### `POST /api/v1/transactions/assess`
Assess transaction risk using sender history, receiver fraud intelligence, rules, and ML.
- **Request:**
```json
{
  "transaction_id": "TXN-001",
  "sender_id": "genuine-user@upi",
  "receiver_upi_id": "local-cafe@upi",
  "amount": 50.0,
  "currency": "INR",
  "transaction_type": "P2M",
  "timestamp": "2026-12-19T12:00:00+05:30",
  "payment_purpose": "personal_transfer"
}
```
*(Note: `sender_id` accepts either a numeric user ID or a UPI ID.)*
- **Response (`200 OK`):**
```json
{
  "transaction_id": "TXN-001",
  "risk_level": "LOW",
  "risk_score": 10,
  "reasons": ["..."],
  "recommended_action": "PROCEED",
  "source_module": "transaction_detection",
  "details": {
    "sender_risk_score": 0.0,
    "receiver_risk_score": 10.0,
    "new_beneficiary": true,
    "intelligence_status": "AVAILABLE",
    "assessment_method": "HYBRID",
    "history_availability": "NO_HISTORY",
    "model_version": "knn",
    "fraud_prediction": false,
    "fraud_probability": 0.002,
    "model_name": "knn",
    "intelligence_indicators": []
  }
}
```
- `GET /api/v1/transactions/health` → Module health.

---

## Module 03 — Fake Payment Screenshot Verification

### `POST /api/v1/merchant/verify-screenshot`
### `POST /api/v1/merchant/orders/{order_id}/verify-screenshot`
Upload a payment screenshot (`multipart/form-data`, field `file`) for OCR, trusted-record comparison, image forensics, and hybrid ML risk scoring.
- **Headers:** `X-Merchant-ID: <merchant_id>`
- **Response (`200 OK`):**
```json
{
  "verification_status": "MATCHED_TO_RECORD",
  "message": "Screenshot details match the server-side payment record. This does not independently confirm bank settlement.",
  "transaction_reference": "DEMO202612190001",
  "extracted_fields": {
    "amount": 100.0,
    "receiver_upi_id": "demo-merchant@upi",
    "payment_timestamp": "2026-12-19T10:00:00+00:00",
    "payment_status": "SUCCESS",
    "sender_upi_id": null,
    "utr": null
  },
  "matched_fields": ["amount", "receiver_upi_id", "payment_timestamp", "payment_status"],
  "mismatched_fields": [],
  "ocr_missing_fields": [],
  "ocr_warnings": [],
  "payment_verification_risk": { "risk_score": 10.0, "risk_level": "LOW" },
  "image_tampering_risk": { "risk_score": 0.0, "risk_level": "LOW", "flagged_for_review": false },
  "ml_assessment": { "model_loaded": true, "predicted_category": "LOW", "ml_score": 0.3 },
  "risk_score": 7.09,
  "risk_level": "LOW",
  "reasons": ["Extracted fields match the trusted demo payment record."],
  "recommended_action": "MATCHED_TO_DEMO_RECORD_NOT_BANK_SETTLEMENT",
  "payment_confirmation_status": "UNAVAILABLE",
  "payment_confirmation_message": "This screenshot check cannot confirm bank settlement."
}
```
- **Possible `verification_status` values:** `MATCHED_TO_RECORD`, `MISMATCH`, `FAILED`, `PENDING`, `NOT_FOUND`, `INCOMPLETE`, `DUPLICATE_REFERENCE`, `FLAGGED_FOR_REVIEW`.
- **Error Responses:** `400` for unsupported extension, corrupted image, or oversized file (`> 5 MB`).

---

## Module 04 — Merchant Protection & Dynamic QR

### Merchant Profile & Orders
- `POST /api/v1/merchant/register` → Register demo merchant (`201`).
- `GET /api/v1/merchant/profile` / `PATCH /api/v1/merchant/profile` → Read/update profile.
- `POST /api/v1/merchant/orders` (`201`), `GET /api/v1/merchant/orders`, `GET /api/v1/merchant/orders/{order_id}`, `PATCH /api/v1/merchant/orders/{order_id}/cancel`, `GET /api/v1/merchant/orders/{order_id}/qr`.

### Payments, Simulation, Dashboard & Alerts
- `POST /api/v1/demo/payments/simulate` → Create simulated payment (`SUCCESS`, `PENDING`, `FAILED`, `INCORRECT_AMOUNT`, `INCORRECT_RECEIVER`, `MISSING`, `DUPLICATE`, `PREVIOUSLY_USED`, `HIGH_RISK`).
- `POST /api/v1/merchant/orders/{order_id}/verify` → Verify order against simulated payment record.
- `GET /api/v1/merchant/orders/{order_id}/payment-status` → Latest verification status.
- `GET /api/v1/merchant/dashboard`, `GET /api/v1/merchant/transactions`, `GET /api/v1/merchant/transactions/export`
- `GET /api/v1/merchant/alerts`, `PATCH /api/v1/merchant/alerts/{alert_id}/read`, `POST /api/v1/merchant/report-fraud`, `POST /api/v1/merchant/integration-events/retry`

### Dynamic QR Sessions
- `POST /api/v1/merchant/qr-sessions` (`201`)
  - **Request:**
    ```json
    {
      "merchant_upi_id": "demo-merchant@upi",
      "merchant_name": "Demo Shop",
      "amount_paise": 25000,
      "order_id": null,
      "transaction_reference": null,
      "description": "Payment for order",
      "validity_minutes": 5,
      "validity_seconds": null,
      "currency": "INR"
    }
    ```
  - **Response (`QrSessionRead`):** Includes `session_id`, `upi_uri`, `payment_status` (`PENDING`, `EXPIRED`, `SUCCESS`, `FAILED`), `confirmation_method` (`MANUAL_DEMO`, `NOTIFICATION_MATCH`), `notification_evidence_status`, `expiry_reason` (`TIMEOUT`, `PAYMENT_RECEIVED`), `created_at` (UTC), and `expires_at` (UTC).
- `GET /api/v1/merchant/qr-sessions/{session_id}` → Polls status and enforces server-side UTC expiration.
- `POST /api/v1/merchant/qr-sessions/{session_id}/demo-confirm?scenario=SUCCESS|PENDING|FAILED` → Manual demo confirmation (`MANUAL_DEMO`). Immediately expires QR (`expires_at = now`) on `SUCCESS`; returns `409` if expired.
- `POST /api/v1/merchant/qr-sessions/{session_id}/verify-notification`
  - **Request:** `{"notification_text": "Received Rs.250.00 from user@upi. UPI Ref: 435218901234"}`
  - **Response:** `QrSessionRead` with `payment_status: "SUCCESS"`, `confirmation_method: "NOTIFICATION_MATCH"`, `verification_status: "VERIFIED_BY_NOTIFICATION"`, and `expires_at` invalidated immediately (`422` on mismatch/outgoing debit/failed, `409` on expired QR or duplicate reference).
