# PayShield AI — Testing Guide & Results

## 1. Automated Test Suites

### Backend (`pytest`)
Run from `c:\Users\Dheemanth.Aluru\Documents\PaySheid-Ai\backend`:
```powershell
..\.venv\Scripts\python.exe -m pytest -q
```
- **Latest Result:** `27 passed` across:
  - `tests/test_communication_intelligence_flow.py` — Communication NLP/URL/UPI extraction, `UNVERIFIED` → `REPORTED` → `VALIDATED` → `REJECTED` lifecycle, deduplication.
  - `tests/test_risk_hardening.py` — Limited-history protection, unverified-report caps, standalone ML caps, unavailable-intelligence handling.
  - `tests/test_transaction_modeling.py` & `tests/test_transaction_report_flow.py` — Transaction model loading, prediction, and report flows.
  - `tests/test_merchant_payment_flow.py` — Merchant registration, orders, payment simulation, screenshot field comparison, QR sessions.
  - `tests/test_synthetic_screenshot_dataset.py` — 7-scenario synthetic screenshot manifest & image verification.
  - `tests/test_issue_fixes.py` — UPI sender history resolution, evidence-based sender/receiver score breakdown, all 7 synthetic screenshots (`MATCHED_TO_RECORD`, `MISMATCH`, `NOT_FOUND`, `FAILED`, `DUPLICATE_REFERENCE`), QR `Asia/Kolkata` 600s countdown, stale-payment isolation, expiration, notification extraction (`verify-notification`), and immediate post-success QR invalidation.

### Frontend (`TypeScript` + `Vitest`)
Run from `c:\Users\Dheemanth.Aluru\Documents\PaySheid-Ai\frontend`:
```powershell
npx tsc --noEmit
npm test
```
- **Latest Result:** `tsc --noEmit` exited `0`; Vitest `3 test files, 12 passed` (`privacyPolicy.test.ts`, `apiBaseUrl.test.ts`, `upiPaymentUri.test.ts`).

### Batch Validation Script (`screenShot_batch_validation.py`)
With `uvicorn` running on `http://127.0.0.1:8000`, run from `backend\`:
```powershell
..\.venv\Scripts\python.exe screenShot_batch_validation.py
```
- **Latest Result:** `9/9 PASSED` (via `TestClient(app)`): health, merchant dashboard, order creation, `FAILED` simulation, `FAILED` screenshot rejection, unsupported extension `400`, corrupted PNG `400`, oversized upload `400`, payment status `200`.

---

## 2. Running the Application Locally

### Terminal 1 — Start FastAPI Backend
```powershell
cd backend; ..\.venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8000 --reload
```

### Terminal 2 — Start Expo Frontend
```powershell
cd frontend; npm start
```
*(In Expo, press `a` for Android emulator, `w` for web, or scan the QR code with Expo Go. Set `EXPO_PUBLIC_API_BASE_URL` in `frontend/.env` to your machine's LAN IP when using a physical device.)*

### Regenerating Datasets & Retraining Screenshot Model (Optional)
```powershell
.venv\Scripts\python.exe backend\scripts\generate_synthetic_screenshot_dataset.py
.venv\Scripts\python.exe backend\scripts\generate_screenshot_training_dataset.py
cd backend; ..\.venv\Scripts\python.exe -m scripts.train_screenshot_model
```

---

## 3. Manual Test Data for All 4 Modules

### Module 01 — Communication Shield
- **LOW:** `Hi, I am at the cafe. Let us meet at 4 PM and split the bill later.`
- **MEDIUM:** `Send 500 to prize-claim-demo@upi to confirm your entry.`
- **HIGH:** `URGENT: Your KYC is blocked today. Click http://verify-kyc-alert.example.com and pay Rs 100 processing fee to kyc-helpdesk@upi immediately.`

### Module 02 — Pre-Payment Safety Check
*(Matches seeded intelligence in `backend/payshield.db`)*
- **LOW:** Sender `genuine-user@upi` (or `1`), Receiver `local-cafe@upi`, Amount `50`, Type `P2M`
- **MEDIUM / Unverified Lead:** Sender `sender-demo@upi`, Receiver `reportedtest@upi`, Amount `18500`, Type `P2P`
- **HIGH (Validated Flag):** Sender `contact-demo@upi`, Receiver `commtest@upi`, Amount `500`, Type `P2P`
- **CRITICAL (Validated Profile):** Sender `known-victim@upi`, Receiver `fraudtest@upi`, Amount `50000`, Type `P2P`
- **Ignored Rejected Flag (`LOW`):** Sender `1`, Receiver `rejectedtest@upi`, Amount `200`, Type `P2P`

### Module 03 — Fake Payment Screenshot Verification
1. Register merchant in Module 04 with `demo-merchant@upi`, create order for `100`, and simulate `SUCCESS` with reference `DEMO202612190001` (and optionally `FAILED` with `DEMO202612190777`).
2. Test images in `backend/datasets/synthetic_screenshots/`:
   - `synthetic_consistent_demo.png` → `MATCHED_TO_RECORD` (`LOW`)
   - `amount_manipulated.png` → `MISMATCH` (`HIGH`)
   - `receiver_manipulated.png` → `MISMATCH` (`HIGH`)
   - `reference_manipulated.png` → `NOT_FOUND` (`MEDIUM`)
   - `fake_reference.png` → `NOT_FOUND` (`MEDIUM`)
   - `failed_payment.png` → `FAILED` (`HIGH`)
   - `duplicate_reference.png` (after `synthetic_consistent_demo.png`) → `DUPLICATE_REFERENCE` (`HIGH`/`CRITICAL`)
   - `tampered_high_risk.png` → `MISMATCH` (`HIGH`, `EDITING_SOFTWARE_METADATA`)

### Module 04 — Merchant Protection & Dynamic QR
- **Merchant Registration:** User ID `demo-user-01`, Merchant `Demo Merchant`, Shop `Shield Cafe`, Email `merchant@example.test`, Phone `+91 9000000000`, UPI `demo-merchant@upi`.
- **Dynamic QR Countdown & Expiry:** Generate with `5 min` (counts down `05:00` → `00:00`) or `30 sec` (`EXPIRING SOON` → `QR CODE EXPIRED`).
- **Manual Confirmation:** Tap **PAYMENT RECEIVED** → **Confirm Received** → QR expires immediately (`QR STATUS: EXPIRED · REASON: PAYMENT RECEIVED`) and displays `PAYMENT SUCCESSFUL`.
- **Notification Extraction (Opt-in):**
  - Valid match: `Received Rs.100.00 from rahul@okaxis to demo-merchant@upi. UPI Ref: 435218901234`
  - Rejected mismatch: `Received Rs.500.00 from rahul@okaxis. UPI Ref: 435218901235`
  - Rejected failed: `Payment of Rs.100.00 failed. Ref: 435218901236`
