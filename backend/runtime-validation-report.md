# Runtime Validation Report

**Updated**: 2026-12-18
**Target**: `C:\Users\Dheemanth.Aluru\Documents\PaySheid-Ai\backend`

## Summary

| Step | Status | Exit Code | Details |
|---|---|---:|---|
| Startup | PASS | 0 | `python -m uvicorn main:app --host 127.0.0.1 --port 8000`; `/health` and `/api/communication/health` returned healthy responses. |
| Integration tests | PASS | 0 | `python -m pytest tests -q`; 16 passed, 0 failed. Uses isolated SQLite test databases. |
| API flow coverage | PASS | 0 | Multi-step communication-to-intelligence, transaction-risk, merchant-report, simulated-payment, and payment-verification flows passed through FastAPI TestClient. |
| OpenAPI | PASS | 0 | Communication analysis, transaction assessment, merchant registration, and screenshot verification routes are present. |
| Browser/mobile | NOT RUN | n/a | Backend-only validation; Eswar's mobile application source has not been provided/integrated. |

**Overall**: PASS for local backend integration and demo flows.

## Test Evidence

Test files:

- `tests/test_risk_hardening.py`
- `tests/test_communication_intelligence_flow.py`
- `tests/test_transaction_report_flow.py`
- `tests/test_merchant_payment_flow.py`

Covered behaviors include:

- High transaction amounts with insufficient sender history do not independently trigger HIGH risk.
- An ML-only high score is capped at MEDIUM without strong independent evidence.
- `REPORTED` and `UNVERIFIED` evidence are treated alike for direct rule scoring; `VALIDATED` evidence contributes once, and `REJECTED` evidence is excluded.
- Communication indicators persist with `analysis_id` and `UNVERIFIED` evidence, are deduplicated across analysis IDs for report counts, and are readable by transaction intelligence.
- Concurrent duplicate submissions remain idempotent; database failures return an unavailable status.
- Legacy receiver-profile counts and event-level communication indicators follow the same evidence-status mapping.
- Merchant reports persist as `REPORTED`.
- Invalid merchant credentials are rejected.
- Successful simulated payments verify and persist as paid.
- Amount/receiver mismatches, pending payments, and failed payments remain unpaid.
- A HIGH risk result does not reverse a payment's separate verification status.

## Environment and Known Gaps

- Database: SQLite; tests use temporary isolated SQLite files. Docker was not available, so no container database was used.
- Node.js: available (`v24.12.0`); browser tests were not run because this validation covers the backend, not a delivered mobile client.
- `backend/requirements.txt` is UTF-8 and declares the backend's runtime dependencies plus pytest for tests. The OCR path also requires a system Tesseract executable.
- Existing model artifacts emit a non-blocking scikit-learn version warning (artifact 1.9.0, runtime 1.9.1).
- Starlette emits a non-blocking TestClient/httpx deprecation warning.
- Real UPI-provider settlement verification and actual NPCI/provider integration are not implemented; payment verification remains simulated/local unless a trusted verification service is configured.
- Schema evolution currently uses the SQLite startup initializer for additive intelligence columns and an index. Alembic is recommended before additional schema changes; versioned Alembic migrations are not yet configured.
- The mobile application is still pending its source repository/branch.
- Screenshot batch validation was not repeated because that module was unchanged by this backend hardening.
