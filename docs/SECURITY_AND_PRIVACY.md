# Security and privacy

## Implemented safeguards

- Pydantic validates API input and constrains amount, names, email/phone syntax, references, and simulator scenarios.
- SQLAlchemy parameterized queries scope profile/order/payment history/CSV/alerts to the supplied merchant ID. Cross-merchant records are not returned.
- Only server-created trusted simulator records can verify a payment in the offline adapter. Screenshot text, customer claims, and browser-submitted success flags are not authoritative.
- Integer paise avoids floating-point money comparisons. Unique constraints and idempotent verification records prevent duplicate paid counts.
- QR payloads are explicit demo tokens, not live UPI instructions. Demo endpoints are separately switchable with `DEMO_MODE`.
- Configurable exact CORS origins, bounded adapter timeouts, no SQL exception details in normal API errors, and environment-based settings.
- A bounded in-process limit of 120 requests per minute per connecting IP for the local demo. It is not a distributed limiter and must be replaced with a trusted edge/API gateway policy in production.
- Alerts are deduplicated and distinguish suspicious/unverified from confirmed fraud. Unavailable intelligence events remain in the database with delivery state.
- No UPI PINs, OTPs, bank passwords, or real banking credentials are requested or stored.

## Important limitations

`X-Merchant-ID` is a local demo identity convention, not secure authentication. There is no password, signed token, shared auth service, distributed rate limiter, CSRF/session security, audit log, encrypted database, or hardened public deployment. The local HTTP adapters need approved authentication and schema validation. SQLite schema creation is not a migration system. This project has not undergone independent security, regulatory, or operational certification and must not be exposed as a real payment system.

## Production checklist / retention

Integrate the team's authenticated identity/authorization; enforce HTTPS, strict CORS, rate limits, secure secrets, input/body limits, logging redaction, request tracing, provider authentication/signatures, replay protection, database migrations, backups, restore drills, monitoring, and service retry/outbox processing. Validate the real payment source and contract with an authorized provider. Minimize sender identifiers and retain only fields needed for verification and dispute windows. Define jurisdictional retention and deletion policies with the responsible organization; support controlled deletion/anonymization requests and securely expire backups. Protect and restrict database/backup access.
