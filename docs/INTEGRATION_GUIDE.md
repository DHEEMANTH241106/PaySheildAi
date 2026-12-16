# Integration guide

This standalone implementation uses adapters so the real team services can be introduced without changing merchant-facing endpoints. No teammate module was available in this repository; all working local integrations are explicitly mocks or the local simulator. Deterministic/offline mock behavior is separated under `app/mocks/`.

## Guna — Module 3 verification

`app/integrations/verification_service.py` calls `POST {VERIFICATION_SERVICE_URL}/verify` with `order_id` and `transaction_reference`. Expected JSON includes `transaction_reference`, `order_id`, `merchant_id`, `amount_paise`, `receiver_upi_id`, `payment_status`, `payment_timestamp`, `source`, and an explicit provider trust assertion (`trusted: true`) or agreed trusted source. Failures return `VERIFICATION_UNAVAILABLE`; untrusted responses never mark an order paid. With no URL, the adapter reads server-created local simulation records.

To replace it, implement the agreed authenticated internal HTTP client in this adapter, map the shared contract fields without changing paise precision, validate merchant/order/reference/source, and set the service URL in `.env`. Never accept browser-supplied OCR or `VERIFIED` as trusted confirmation.

## Karthik — Module 2 risk assessment

`app/integrations/transaction_risk_service.py` calls `POST {RISK_SERVICE_URL}/assess` with the transaction ID. Expected response: risk level (`LOW/MEDIUM/HIGH`), score, reasons, recommended action, and provider reference. Mock risk is deterministic (`sender_id=demo-high-risk` => HIGH). Assessments are stored separately. HIGH risk creates an alert but does not reverse or negate an independently verified payment.

Replace the mock by setting the URL and adapting the agreed request/authentication contract. Return only permitted explanations and avoid persisting unnecessary sender identity.

## Dheemanth — shared fraud intelligence

`app/integrations/fraud_intelligence_service.py` POSTs events to `{FRAUD_INTELLIGENCE_URL}/events`. Merchant evidence includes event ID, module, merchant/order IDs, event type, severity, review status, description, and timestamp. The local outbox persists events and records `submitted=false` when no service responds; reports and mismatch events do not label a person as fraudulent. Retry attempts are retained for future operational retry tooling.

Replace the adapter with the approved common event contract, authentication, and delivery/retry policy. Unsent events remain in the database; a merchant-scoped `POST /api/v1/merchant/integration-events/retry` retries up to 50 local events. Do not remove local evidence on a transient failure.

## Eswar — frontend

`app/static` is a small working vanilla JS console, served at `/merchant`. It uses the REST routes documented in `API_DOCUMENTATION.md`, sends `X-Merchant-ID`, and does not own business logic. A React/Vite frontend can call the same endpoints; set `ALLOWED_ORIGINS` to the exact frontend origins and expose the local merchant identity only in a demo environment.

## Surya — indirect signal flow

No direct communication-analysis API is implemented. Surya's permitted risk/event signals can reach this module through Dheemanth's shared fraud-intelligence or Karthik's transaction risk service; the merchant module consumes only those service responses. No SMS, WhatsApp, or message content is collected here.

## Configuration

Copy `.env.example` to `.env`. Configure `VERIFICATION_SERVICE_URL`, `RISK_SERVICE_URL`, and `FRAUD_INTELLIGENCE_URL` only after the team defines an authenticated internal contract. All adapters have a bounded HTTP timeout. An empty URL selects the local mock/offline behavior; it is not evidence of live service integration.
