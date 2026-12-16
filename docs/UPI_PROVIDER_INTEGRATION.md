# Future authorized payment-provider integration

This demo does not connect to UPI or process real money. In a future deployment, only an authorized organization/provider partnership and a reviewed provider contract can supply trusted payment status.

Expected integration pattern:

1. The merchant creates an order with amount, currency, registered receiver, expiry and an opaque merchant order reference.
2. An authorized provider creates the real payment intent/QR; this application must not build a live UPI URI itself.
3. A provider-signed webhook or authenticated status API reports final transaction reference, credited receiver, exact amount/currency, status, and provider timestamp.
4. The integration validates signature/identity, replay protection, transaction uniqueness, merchant/order binding, timestamp, and final status; persist the raw provider event only according to the agreed retention policy.
5. The merchant adapter maps a verified provider event into the existing trusted verification contract. Only successful, exact, correctly routed payments can mark an order `PAID`; pending, failed, duplicate, late, and unavailable outcomes stay separate.
6. Add a provider sandbox and contract tests, operational reconciliation, idempotent webhook handling, key rotation, incident procedures, dispute handling, and independent legal/security review before any production exposure.

The current simulator, QR token, and mock adapters must be disabled/replaced for this integration. Do not collect customer UPI PINs/OTPs or claim certification based on this code.
