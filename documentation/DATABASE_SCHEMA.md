# PayShield AI — Database Architecture & Schema

## Overview
- **Database Engine:** SQLite (`backend/payshield.db`)
- **ORM:** SQLAlchemy (`declarative_base()` in [connection.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/database/connection.py))
- **Initialization & Safe Migrations:** `initialize_database()` in `backend/database/connection.py` creates missing tables via `Base.metadata.create_all()` and runs idempotent `ALTER TABLE` checks (e.g., `users.upi_id`, `communication_flags.analysis_id`, `communication_flags.indicator_key`, `merchant_qr_payment_sessions.confirmation_method`, `notification_evidence_status`, `expiry_reason`) plus unique index creation.
- **Timezone Policy:** All `DateTime(timezone=True)` columns store UTC timestamps (`datetime.now(timezone.utc)` or SQLite `CURRENT_TIMESTAMP`). Backend routes normalize naive SQLite `datetime` values to UTC before serialization.

---

## Entity-Relationship Overview

```mermaid
erDiagram
    users ||--o{ transactions : "sends"
    users ||--o{ merchant_orders : "owns"
    transactions ||--o{ risk_assessments : "evaluated_by"

    merchant_protection_merchants ||--o{ merchant_protection_orders : "creates"
    merchant_protection_merchants ||--o{ merchant_protection_payments : "receives"
    merchant_protection_merchants ||--o{ merchant_protection_verifications : "verifies"
    merchant_protection_merchants ||--o{ merchant_protection_alerts : "notified"
    merchant_protection_merchants ||--o{ merchant_protection_fraud_reports : "reports"
    merchant_protection_merchants ||--o{ merchant_protection_risk_assessments : "assesses"
    merchant_protection_merchants ||--o{ merchant_protection_intelligence_events : "logs"
    merchant_protection_merchants ||--o{ merchant_qr_payment_sessions : "generates"
    merchant_protection_merchants ||--o{ merchant_screenshot_verifications : "checks"

    merchant_protection_orders ||--o{ merchant_protection_payments : "paid_by"
    merchant_protection_orders ||--o{ merchant_protection_verifications : "verified_by"
    merchant_protection_orders ||--o{ merchant_qr_payment_sessions : "linked_to"
    merchant_qr_payment_sessions ||--o{ merchant_qr_session_audit_logs : "audited_by"
```

---

## Part 1 — Core & Shared Fraud Intelligence Tables
Defined in [tables.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/database/tables.py).

### 1. `users`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | Numeric sender/user ID |
| `name` | `String(100)` | `NOT NULL` | Display name |
| `email` | `String(150)` | `UNIQUE`, indexed | User email |
| `upi_id` | `String(150)` | `UNIQUE`, indexed, nullable | UPI handle for sender lookup |
| `password_hash` | `String(255)` | nullable | Optional credential hash |
| `role` | `String(30)` | `NOT NULL`, default `"user"` | Role (`user`, `demo`, etc.) |
| `is_active` | `Boolean` | default `True` | Active flag |
| `created_at` | `DateTime(timezone=True)` | `server_default=func.now()` | Creation timestamp |

### 2. `transactions`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | |
| `transaction_ref` | `String(100)` | `UNIQUE`, indexed | Unique transaction reference |
| `sender_id` | `Integer` | FK → `users.id`, `NOT NULL` | Sender user ID |
| `receiver_upi_id` | `String(150)` | `NOT NULL` | Receiver UPI ID |
| `amount` | `Float` | `NOT NULL` | Amount in INR |
| `transaction_type` | `String(30)` | default `"P2P"` | `P2P`, `P2M`, `OTHER` |
| `transaction_status` | `String(30)` | default `"PENDING"` | Transaction status |
| `created_at` | `DateTime(timezone=True)` | `server_default=func.now()` | Used for 24h velocity window |

### 3. `receiver_risk_profiles`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | |
| `receiver_upi_id` | `String(150)` | `UNIQUE`, indexed | Normalized receiver UPI |
| `risk_score` | `Float` | default `0` | Aggregate receiver risk score |
| `total_reports` | `Integer` | default `0` | Total reports count |
| `validated_reports` | `Integer` | default `0` | Validated fraud reports count |
| `last_updated` | `DateTime(timezone=True)` | `onupdate=func.now()` | Last update timestamp |

### 4. `communication_flags`
Stores shared fraud indicators submitted by Module 01 and Merchant Protection.
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | |
| `message_text` | `Text` | nullable | Optional sample/note text |
| `suspicious_upi_id` | `String(150)` | indexed, nullable | Extracted UPI indicator |
| `suspicious_url` | `Text` | nullable | Extracted URL indicator |
| `analysis_id` | `String(64)` | nullable | Source analysis ID (`COMM-...`) |
| `indicator_key` | `String(64)` | nullable | SHA-256 of `type:normalized_value` |
| `risk_score` | `Float` | default `0` | Indicator risk score |
| `risk_level` | `String(20)` | nullable | `LOW`, `MEDIUM`, `HIGH` |
| `evidence_status` | `String(30)` | default `"UNVERIFIED"` | `UNVERIFIED`, `REPORTED`, `VALIDATED`, `REJECTED` |
| `created_at` | `DateTime(timezone=True)` | `server_default=func.now()` | Creation timestamp |
- **Unique Index:** `uq_communication_flags_analysis_indicator` on `(analysis_id, indicator_key)`.

### 5. `fraud_reports`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | |
| `reported_upi_id` | `String(150)` | `NOT NULL`, indexed | Reported UPI ID |
| `report_description` | `Text` | nullable | Report details |
| `evidence_reference` | `String(255)` | nullable | Evidence reference |
| `review_status` | `String(30)` | default `"PENDING"` | Review state |
| `created_at` | `DateTime(timezone=True)` | `server_default=func.now()` | |

### 6. `payment_records`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `id` | `Integer` | PK, indexed | |
| `transaction_ref` | `String(100)` | `UNIQUE`, indexed | |
| `payer_upi_id` | `String(150)` | nullable | Used in UPI sender history lookup |
| `receiver_upi_id` | `String(150)` | `NOT NULL` | |
| `amount` | `Float` | `NOT NULL` | |
| `payment_status` | `String(30)` | `NOT NULL` | |
| `created_at` | `DateTime(timezone=True)` | `server_default=func.now()` | |

### 7. `merchant_orders` & 8. `risk_assessments`
- `merchant_orders`: Core order table (`id`, `merchant_id` FK → `users.id`, `order_ref` unique, `amount`, `receiver_upi_id`, `order_status`, `created_at`).
- `risk_assessments`: Risk log (`id`, `transaction_id` FK → `transactions.id`, `source_module`, `risk_score`, `risk_level`, `reasons`, `recommended_action`, `created_at`).

---

## Part 2 — Merchant Protection, Dynamic QR & Screenshot Tables
Defined in [models.py](file:///c:/Users/Dheemanth.Aluru/Documents/PaySheid-Ai/backend/merchant_protection/models.py).

### 9. `merchant_protection_merchants`
- `merchant_id` (`String(36)`, PK), `user_id` (`UNIQUE`, indexed), `merchant_name`, `shop_name`, `email` (`UNIQUE`, indexed), `phone_number`, `registered_upi_id` (`UNIQUE`), `is_active`, `created_at`, `updated_at`.

### 10. `merchant_protection_orders`
- `order_id` (`String(36)`, PK), `merchant_id` (FK), `product_name`, `description`, `expected_amount_paise` (`Integer`), `currency` (`"INR"`), `receiver_upi_id`, `order_status` (`PENDING`, `PAID`, `CANCELLED`), `payment_reference` (`UNIQUE`), `created_at`, `expires_at`, `updated_at`.
- **Index:** `ix_mp_orders_merchant_created` on `(merchant_id, created_at)`.

### 11. `merchant_protection_payments`
- `payment_id` (`String(36)`, PK), `transaction_reference` (`UNIQUE`, indexed), `order_id` (FK, nullable), `merchant_id` (FK), `sender_id`, `receiver_upi_id`, `amount_paise` (`Integer`), `currency`, `payment_status` (`SUCCESS`, `PENDING`, `FAILED`), `source` (`SIMULATED_PAYMENT_RECORD`, `NOTIFICATION_EXTRACTED_PROTOTYPE`), `payment_timestamp`, `created_at`.

### 12. `merchant_protection_verifications`
- `verification_id` (`String(36)`, PK), `merchant_id` (FK), `order_id` (FK), `transaction_reference`, `verification_status`, `amount_paise`, `receiver_upi_id`, `reasons` (JSON), `source`, `risk_level`, `created_at`.
- **Constraints:** `uq_mp_verification_order_reference` on `(order_id, transaction_reference)`; index `ix_mp_verification_merchant_created`.

### 13. `merchant_protection_alerts`, 14. `merchant_protection_fraud_reports`, 15. `merchant_protection_risk_assessments`, 16. `merchant_protection_intelligence_events`
- Store deduplicated merchant security alerts (`deduplication_key` unique), merchant-submitted fraud reports (`UNREVIEWED`), order-level risk assessments, and outbox-style fraud intelligence submission events (`submitted`, `attempts`).

### 17. `merchant_qr_payment_sessions`
| Column | Type | Constraints / Default | Notes |
| --- | --- | --- | --- |
| `session_id` | `String(36)`, PK | | UUID session ID |
| `merchant_id` | `String(36)` | FK, indexed | |
| `merchant_upi_id` | `String(100)` | `NOT NULL` | Target UPI ID |
| `merchant_name` | `String(120)` | nullable | Optional display name |
| `amount_paise` | `Integer` | nullable | Optional fixed amount |
| `currency` | `String(3)` | default `"INR"` | |
| `order_id` | `String(36)` | FK, nullable | Optional linked order |
| `order_reference` | `String(100)` | nullable | |
| `transaction_reference` | `String(100)` | nullable | |
| `description` | `Text` | nullable | |
| `upi_uri` | `Text` | `NOT NULL` | `upi://pay?...` payload |
| `payment_status` | `String(24)` | default `"PENDING"`, indexed | `PENDING`, `SUCCESS`, `EXPIRED`, `FAILED` |
| `transaction_id` | `String(100)` | nullable | Confirmed reference |
| `received_amount_paise` | `Integer` | nullable | Confirmed amount |
| `payment_timestamp` | `DateTime(timezone=True)` | nullable | UTC confirmation time |
| `verification_status` | `String(32)` | nullable | `VERIFIED`, `VERIFIED_BY_NOTIFICATION`, etc. |
| `confirmation_method` | `String(32)` | nullable | `MANUAL_DEMO`, `NOTIFICATION_MATCH` |
| `notification_evidence_status` | `String(40)` | nullable | `PAYMENT_NOTIFICATION_MATCHED`, etc. |
| `expiry_reason` | `String(40)` | nullable | `TIMEOUT`, `PAYMENT_RECEIVED` |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL` | UTC creation time |
| `expires_at` | `DateTime(timezone=True)` | `NOT NULL` | UTC expiry (set to `now` on `SUCCESS`) |
| `updated_at` | `DateTime(timezone=True)` | `NOT NULL` | |

### 18. `merchant_qr_session_audit_logs`
- `log_id` (`String(36)`, PK), `session_id` (FK → `merchant_qr_payment_sessions.session_id`, indexed), `merchant_id` (FK), `event_type` (`ACTIVE`, `EXPIRED`, `PAYMENT_RECEIVED`), `confirmation_method`, `detail`, `created_at`.
- **Index:** `ix_qr_audit_session_created` on `(session_id, created_at)`.

### 19. `merchant_screenshot_verifications`
- `verification_id` (`String(36)`, PK), `merchant_id` (FK), `order_id` (FK, nullable), `transaction_reference`, `utr`, `image_sha256` (`String(64)`), `verification_status`, `risk_score`, `reasons` (JSON), `created_at`.
- **Index:** `ix_screenshot_verification_merchant_ref` on `(merchant_id, transaction_reference)` — powers duplicate image hash and duplicate transaction reference detection.
