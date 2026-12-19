# PayShield AI – Final API Contracts

## 1. Project Overview

**Project Name:** PayShield AI  
**Tagline:** Making Digital Payments Safer, Smarter, and More Trustworthy.

PayShield AI is an integrated AI-powered fraud detection and prevention system designed to improve the security of digital payment workflows.

The system consists of four interconnected modules that communicate through a common backend and shared fraud-intelligence database.

The primary objective is not to build a separate UPI application. Instead, PayShield AI acts as a specialized fraud-detection layer that can be integrated with existing payment workflows, subject to the required provider approvals and technical permissions.

For the current prototype, all payment transactions and QR-based payment flows will be simulated.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js + Vite |
| Styling | Tailwind CSS |
| Backend | Python + FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| API Validation | Pydantic |
| Machine Learning | Scikit-learn |
| Image Processing | OpenCV |
| OCR | Tesseract / Pytesseract |
| API Testing | Postman |
| Version Control | Git + GitHub |
| Backend Server | Uvicorn |

---

## 3. Project Team and Module Responsibilities

| Team Member | Module / Responsibility |
|---|---|
| Surya | Fraud Communication Detection |
| Karthik | Sender and Receiver Transaction Fraud Detection |
| Guna | Fake Payment Verification |
| Dileep | Merchant Protection |
| Eswar | Frontend Development |
| Dheemanth | Backend Architecture, Database, Shared Fraud Intelligence, Integration and Testing |

---

## 4. Overall System Architecture

The four modules must not operate as completely independent systems. They must share relevant fraud information through the common backend.

### Architecture Flow

```text
                  REACT FRONTEND
                        |
                        |
                  FASTAPI BACKEND
                        |
          +-------------+-------------+
          |             |             |
          |             |             |
   Communication   Transaction    Merchant
    Detection       Detection     Protection
          |             |             |
          |             |             |
          +-------------+-------------+
                        |
               SHARED FRAUD
              INTELLIGENCE ENGINE
                        |
                 SQLITE DATABASE
                        |
              PAYMENT VERIFICATION
```

### Interconnection Example

1. A user receives a suspicious SMS containing a UPI ID.
2. The Communication Detection module analyzes the message.
3. The suspicious UPI ID is extracted and stored as a fraud indicator in the shared database.
4. Later, a user attempts a simulated transaction to that UPI ID.
5. The Transaction Detection module checks the shared fraud indicators.
6. If a matching indicator exists, it contributes to the transaction risk score.
7. The final risk assessment is stored in the database.
8. Merchant Protection can use relevant risk information to display warnings or take appropriate prototype actions.

**Important:** A suspicious indicator does not automatically prove fraud. It should contribute to the risk assessment based on its evidence status, confidence and other available information.

---

# 5. Module 1 – Fraud Communication Detection

**Module Owner:** Surya

### Purpose

Analyze SMS or WhatsApp messages to identify possible phishing, fake payment requests, suspicious links, fraudulent offers and suspicious UPI IDs.

### API Endpoint

`POST /api/communication/analyze`

### Request

```json
{
  "message": "Congratulations! You won a cashback reward. Send money to reward123@upi to claim it."
}
```

### Expected Response

```json
{
  "analysis_id": "generated-analysis-id",
  "message_status": "SUSPICIOUS",
  "risk_level": "HIGH",
  "risk_score": 90,
  "extracted_upi_ids": [
    "reward123@upi"
  ],
  "extracted_urls": [],
  "risk_reasons": [
    "Suspicious reward claim",
    "Unusual payment request"
  ],
  "recommended_action": "DO_NOT_PAY_AND_VERIFY",
  "fraud_intelligence_status": "INDICATOR_SUBMITTED",
  "source_module": "communication_detection"
}
```

### Expected Functionality

- Analyze message content.
- Identify suspicious language and patterns.
- Extract UPI IDs.
- Extract URLs.
- Generate a risk score.
- Identify risk level.
- Provide reasons for the risk assessment.
- Recommend an appropriate action.
- Share extracted fraud indicators with the common backend.

### Database Integration

The module must store relevant information in the shared database.

Potential mapping:

- `communication_flags` – analyzed suspicious messages.
- `fraud_indicators` – normalized extracted UPI IDs and URLs (proposed shared table).

### Inter-module Communication

The extracted indicators must be accessible to the Transaction Detection module.

**Important:** The presence of a URL or UPI ID alone must not classify a message as fraudulent.

---

# 6. Module 2 – Sender and Receiver Transaction Fraud Detection

**Module Owner:** Karthik

### Purpose

Analyze transaction details and identify potentially fraudulent transactions by evaluating sender information, receiver information, transaction amount, transaction history and shared fraud indicators.

### API Endpoint

`POST /api/v1/transactions/assess`

### Request

```json
{
  "transaction_id": "TXN-101",
  "sender_id": "USER001",
  "receiver_upi_id": "receiver456@upi",
  "amount": 5000.00,
  "currency": "INR",
  "transaction_type": "UPI",
  "timestamp": "2026-12-15T10:30:00",
  "payment_purpose": "personal_transfer"
}
```

### Expected Response

```json
{
  "transaction_id": "TXN-101",
  "risk_score": 85,
  "risk_level": "HIGH",
  "reasons": [
    "Receiver has a suspicious fraud indicator",
    "Unusual transaction amount"
  ],
  "recommended_action": "WARN_AND_REVIEW",
  "source_module": "transaction_detection"
}
```

### Expected Functionality

- Validate transaction details.
- Analyze sender and receiver information.
- Analyze transaction amount and available transaction history.
- Check the shared fraud indicators.
- Calculate a transaction risk score.
- Generate a risk level.
- Recommend an action.
- Return the risk assessment. The current endpoint does not persist transaction history.

### Database Integration

Use the existing database tables:

- `transactions`
- `receiver_risk_profiles`
- `risk_assessments`

The module may also read:

- `fraud_indicators` (proposed shared table).

### Important ID Clarification

The following fields must be kept separate:

- `sender_id` – internal user ID.
- `sender_upi_id` – sender's UPI ID.
- `receiver_upi_id` – receiver's UPI ID.

Do not use a UPI ID as a foreign key to the `users` table.

### Inter-module Communication

The module must:

1. Read suspicious UPI IDs and URLs from shared fraud intelligence.
2. Consider matching indicators during risk calculation.
3. Store the final transaction risk assessment.
4. Make relevant risk information available to Merchant Protection.

**Important:** `BLOCK` is only a simulated recommendation in the prototype. The system does not directly block real UPI transactions.

---

# 7. Module 3 – Fake Payment Verification

**Module Owner:** Guna

### Purpose

Verify whether a payment screenshot corresponds to a genuine payment record in the trusted simulated payment database.

The system must not trust a screenshot alone as proof of payment.

### API Endpoints

**1. Upload Screenshot**

`POST /api/v1/verification/upload`

Content type: `multipart/form-data`

Request field:

```text
file: payment_screenshot.png
```

Expected response:

```json
{
  "upload_id": "UPL1001",
  "status": "READY_FOR_PROCESSING"
}
```

**2. Verify Payment**

`POST /api/v1/verification/verify`

Request:

```json
{
  "upload_id": "UPL1001",
  "merchant_id": "MER001",
  "order_id": "ORD1001"
}
```

Expected response:

```json
{
  "verification_id": "VER1001",
  "order_id": "ORD1001",
  "merchant_id": "MER001",
  "result": "VERIFIED",
  "payment_details": {
    "amount": 1500.00,
    "receiver_upi": "merchant@upi",
    "transaction_reference": "TXN123456",
    "timestamp": "2026-12-15T10:30:00",
    "payment_status": "SUCCESS"
  }
}
```

**3. Get Verification Result**

`GET /api/v1/verification/{verification_id}`

**4. Health Check**

`GET /api/v1/verification/health`

### Possible Verification Results

| Result | Meaning |
|---|---|
| VERIFIED | Screenshot details match a trusted successful payment record. |
| PENDING | Payment record exists but is not confirmed as successful. |
| MISMATCH | Screenshot details do not match the trusted payment record. |
| NOT_FOUND | No corresponding trusted payment record exists. |

OCR or image-processing failures must be treated as processing errors, not automatically as `NOT_FOUND`.

### Expected Functionality

- Accept payment screenshots.
- Validate image type and size.
- Extract payment details using OCR.
- Perform image-processing checks.
- Retrieve the corresponding trusted payment record.
- Compare amount, receiver UPI ID and transaction reference.
- Return the verification result.
- Make the result available to Merchant Protection.

### Database Integration

Use:

- `payment_records`
- `merchant_orders`

The trusted payment records must originate from the simulated payment backend, not from uploaded screenshots.

### Important Integration Requirement

Guna and Dileep must agree on the upload and verification flow.

Dileep's Merchant Protection module should call Guna's verification functionality rather than implementing a second OCR and payment-verification system.

### Security Requirements

- Accept JPG, JPEG and PNG files.
- Apply a maximum upload size of 5 MB.
- Generate random filenames.
- Validate file signatures and image decoding.
- Restrict access to uploaded evidence.
- Avoid logging sensitive payment information.
- Define temporary file cleanup and retention policies.

---

# 8. Module 4 – Merchant Protection

**Module Owner:** Dileep

### Purpose

Protect merchants from fake payment screenshots, suspicious transactions and fraudulent payment confirmations.

The module manages merchant registration, orders, simulated payment requests, payment verification and transaction history.

### Proposed API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/merchant/register` | Register merchant |
| POST | `/api/v1/merchant/orders` | Create merchant order |
| GET | `/api/v1/merchant/orders/{order_id}/qr` | Retrieve simulated QR code |
| GET | `/api/v1/merchant/orders/{order_id}/status` | Check order status |
| POST | `/api/v1/merchant/orders/{order_id}/verify` | Verify payment |
| GET | `/api/v1/merchant/dashboard/{merchant_id}` | Retrieve merchant dashboard |
| GET | `/api/v1/merchant/transactions/{merchant_id}` | Retrieve merchant transactions |

### Expected Functionality

- Register merchants.
- Create orders.
- Generate simulated payment QR codes.
- Maintain order status.
- Verify payment screenshots through Module 3.
- Retrieve transaction history.
- Display fraud alerts.
- Use transaction risk information from Module 2.
- Update order status only after trusted payment confirmation.

### Database Integration

Use:

- `users`
- `merchant_orders`
- `payment_records`
- `transactions`
- `risk_assessments`

### Important Integration Requirements

1. Merchant orders must have unique order IDs.
2. Every order must have an associated merchant ID.
3. Payment verification must use the trusted payment records.
4. An order must remain `PENDING` until successful payment verification.
5. Only a `VERIFIED` result should authorize order completion in the prototype.
6. Merchants must only access their own orders and transactions through authenticated authorization.
7. QR generation is simulated and does not initiate a real UPI payment.

---

# 9. Shared Database Architecture

The current backend already contains the following eight SQLAlchemy tables.

| Table | Purpose |
|---|---|
| `users` | Stores user and merchant account information. |
| `transactions` | Stores transaction information. |
| `receiver_risk_profiles` | Stores receiver risk information. |
| `communication_flags` | Stores suspicious communication records. |
| `fraud_reports` | Stores reported fraudulent entities. |
| `payment_records` | Stores trusted simulated payment records. |
| `merchant_orders` | Stores merchant order information. |
| `risk_assessments` | Stores risk assessment results from different modules. |

### Proposed Additional Table

`fraud_indicators`

Purpose: Store normalized fraud indicators extracted from different modules.

Suggested fields:

| Column | Type / Purpose |
|---|---|
| id | Primary key |
| indicator_type | UPI_ID / URL |
| indicator_value | Extracted UPI ID or URL |
| source_module | Module that identified it |
| risk_score | Associated risk score |
| confidence | Confidence value, if available |
| evidence_status | UNVERIFIED / REVIEWED / CONFIRMED |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

This table is proposed for discussion and should not be created until the team agrees on the shared indicator format.

### Database Mapping Decisions

| Module Requirement | Existing / Proposed Database Table |
|---|---|
| Transaction history | `transactions` |
| Fraud audit logs | `risk_assessments` |
| Suspicious messages | `communication_flags` |
| Shared suspicious entities | Proposed `fraud_indicators` |
| Trusted payment records | `payment_records` |
| Merchant orders | `merchant_orders` |
| Receiver risk information | `receiver_risk_profiles` |

**Important:** SQLAlchemy `create_all()` creates missing tables but does not automatically add or modify columns in existing tables. Use database migrations when changing the schema.

For monetary values, prefer `Decimal` with SQLAlchemy `Numeric` instead of floating-point values when finalizing the database design.

---

# 10. Shared API Standards

All modules must follow the same API conventions.

### API Versioning

Use:

`/api/v1/`

### Naming Convention

- Use lowercase endpoint names.
- Use snake_case for JSON fields.
- Use consistent field names across modules.
- Use ISO 8601 for timestamps.
- Use appropriate HTTP methods.

### Standard Risk Levels

```text
LOW
MEDIUM
HIGH
CRITICAL
```

### Standard Risk Score

```text
0 to 100
```

A risk score represents an estimated level of risk, not a guarantee that fraud has occurred.

### Standard Transaction Recommendations

```text
ALLOW
FLAG_FOR_REVIEW
BLOCK
REQUEST_STEP_UP_AUTH
```

For the prototype, these are recommendations only.

### Standard Payment Status

```text
PENDING
SUCCESS
FAILED
```

### Standard Error Response

All APIs should return a consistent error structure.

Example:

```json
{
  "detail": "Invalid transaction amount",
  "error_code": "INVALID_AMOUNT"
}
```

---

# 11. Inter-Module Communication Flow

### Communication Detection → Transaction Detection

- Surya extracts suspicious UPI IDs and URLs.
- The backend stores them in `fraud_indicators`.
- Karthik retrieves matching indicators during transaction analysis.

### Transaction Detection → Merchant Protection

- Karthik stores transaction risk assessments.
- Dileep retrieves relevant risk information.
- Merchant Protection displays warnings or appropriate actions.

### Merchant Protection → Fake Payment Verification

- Dileep creates a merchant order.
- The merchant uploads a payment screenshot.
- Dileep invokes Guna's upload and verification APIs.
- Guna extracts details and compares them against trusted payment records.
- The verification result is returned to Dileep.
- Dileep updates the order only when payment is verified.

### Fake Payment Verification → Shared Backend

- Guna reads trusted simulated payment records.
- Guna stores verification results or makes them available through the common backend.
- Merchant Protection consumes the result.

---

# 12. Decisions to Finalize Before Integration

The following points must be agreed upon by the respective module owners.

| No. | Decision | Responsible Members |
|---|---|---|
| 1 | Final shared fraud-indicator JSON structure | Surya + Karthik |
| 2 | Final UPI ID and internal user ID field names | Karthik + Backend |
| 3 | Final transaction database mapping | Karthik + Backend |
| 4 | Whether `fraud_indicators` is required as a separate table | Backend + Surya + Karthik |
| 5 | Merchant ID and order ID format | Guna + Dileep |
| 6 | Payment record fields required for verification | Guna + Dileep + Backend |
| 7 | Screenshot upload and verification sequence | Guna + Dileep |
| 8 | Complete merchant request and response JSON structures | Dileep |
| 9 | Standard risk levels and action names | All module owners |
| 10 | Final database schema changes | Backend |

---

# 13. Integration Development Plan

The project will be integrated into one FastAPI backend application using modular routers and services. Separate microservices are not required for the current prototype.

### Stage 1 – Contract Finalization

- Review all four module contracts.
- Finalize request and response structures.
- Finalize database mappings.
- Agree on shared fraud-indicator format.
- Agree on payment verification flow.

### Stage 2 – Backend Foundation

- Configure database connection.
- Finalize SQLAlchemy models.
- Create Pydantic request and response schemas.
- Configure shared services.
- Create modular API routers.

### Stage 3 – Module API Integration

- Integrate Communication Detection.
- Integrate Transaction Detection.
- Integrate Fake Payment Verification.
- Integrate Merchant Protection.

### Stage 4 – Shared Intelligence Integration

- Connect Communication Detection with Transaction Detection.
- Connect Transaction Detection with Merchant Protection.
- Connect Merchant Protection with Fake Payment Verification.

### Stage 5 – Testing

- Test every endpoint independently.
- Test request validation.
- Test database operations.
- Test module-to-module communication.
- Test normal and suspicious scenarios.
- Test error handling.

### Stage 6 – Frontend Integration and Local Deployment

- Connect React frontend to FastAPI.
- Test frontend-to-backend communication.
- Verify all module workflows.
- Run the complete system locally.
- Prepare documentation and demonstration.

---

# 14. Important Project Constraints

1. The current project is a local prototype.
2. Payment transactions and QR codes are simulated.
3. The system does not directly access or block real UPI transactions.
4. UPI PINs must never be collected or stored.
5. Payment screenshots alone are not trusted proof of payment.
6. Trusted payment records must originate from the simulated payment backend.
7. Fraud indicators must be treated according to their evidence status and confidence.
8. Merchant data must be protected using authentication and authorization.
9. All modules must use the common backend and shared database.
10. API contracts and database changes must be agreed upon before integration.

---

## 15. Current Backend Status

The initial backend foundation has been created.

Completed:

- Project directory structure.
- Python virtual environment.
- FastAPI application.
- Root endpoint.
- Health-check endpoint.
- SQLite database connection.
- SQLAlchemy setup.
- Eight initial database tables.
- Database schema documentation.
- GitHub repository.

Pending:

- Final API contract approval.
- Shared fraud-intelligence service.
- Pydantic schemas.
- Module API routers.
- Database schema finalization.
- Module integration.
- End-to-end testing.
- Frontend integration.

---

## 16. Final Integration Objective

The final PayShield AI prototype should demonstrate how four different fraud-detection modules work together through one common backend.

The main innovation to demonstrate is the sharing and reuse of fraud intelligence across different payment-related workflows.

For example, a suspicious UPI ID identified in a communication can later influence a transaction risk assessment, while payment verification can help a merchant avoid accepting a fake payment confirmation.

The system should demonstrate a complete integrated fraud-detection workflow rather than four independent demonstrations.