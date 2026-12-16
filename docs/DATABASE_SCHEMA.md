# Database schema

SQLite is the default backend; SQLAlchemy creates missing tables at startup and does not drop existing data. Timestamps are recorded as UTC datetimes. Money is stored as integer paise; no floating-point amount columns are used.

| Table | Primary key | Important columns and constraints |
|---|---|---|
| `merchants` | `merchant_id` | `user_id`, `email` unique; merchant/shop names, phone, syntactically checked registered UPI ID, active flag, created/updated timestamps. |
| `merchant_orders` | `order_id` | FK `merchant_id`; product and description; `expected_amount_paise` INTEGER; currency; copied receiver; status; unique `payment_reference`; created, expiry, updated timestamps. Indexes on merchant and status/creation lookup. |
| `payment_records` | `payment_id` | Unique transaction reference, optional FK order, merchant FK, demo sender ID, receiver, amount in paise, currency, `SUCCESS/PENDING/FAILED`, source label, payment and creation timestamps. |
| `payment_verifications` | `verification_id` | Merchant and order FKs, transaction reference, verification status, claimed trusted amount/receiver, JSON reasons, provider source, risk level, timestamp. Unique `(order_id, transaction_reference)` prevents duplicate verified rows. |
| `merchant_alerts` | `alert_id` | Merchant FK, optional order FK, type, severity, message, unique deduplication key, read flag, timestamp. |
| `merchant_fraud_reports` | `report_id` | Merchant FK, optional order FK, report description/reference, review status, timestamp. Reports are not a fraud verdict. |
| `merchant_risk_assessments` | `assessment_id` | Merchant and order FKs, transaction reference, risk level/score, reasons, recommended action, service reference, timestamp. |
| `fraud_intelligence_events` | `event_id` | Merchant and optional order FKs, event type/severity/description, review status, delivery flag and retry-attempt count, timestamp. Unsent events remain for later retry. |

Relationships: a merchant has many orders, payment records, verifications, alerts, reports, risk assessments and intelligence events. Orders have many payment claims/records over time. A successful verification uniquely links one transaction reference to an order; a reference already verified for a different order is rejected as a duplicate claim.

SQLite `create_all` is intentionally nondestructive but is not a migration tool. For future schema changes, add versioned migrations and back up the database before applying them. Backup by stopping the service and copying the `.db` file; restore by stopping the service, preserving a copy of the current file, then replacing it with the verified backup.
