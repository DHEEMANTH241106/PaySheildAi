# Merchant workflow

1. Register a profile with shop information and a demonstration UPI-like receiver. This checks syntax, not account ownership.
2. Authenticate locally with the profile's `X-Merchant-ID`.
3. Create an order using an exact positive integer paise amount. The app copies the receiver from the server-side profile and sets the order `PENDING` with an expiry.
4. Display the per-order QR. It is an opaque `PAYSHIELD-DEMO|NO-REAL-MONEY` token; it is not usable to transfer money.
5. In demo mode, simulate a payment outcome. A server-side simulated record is distinct from a merchant/customer claim.
6. Submit a transaction reference for verification. The adapter checks trusted record, ownership/order, exact amount, receiver, payment state, duplicate reference, order state, and time window.
7. Only trusted successful matches set the order to `PAID`. Missing claims are unverified, pending remains pending, failed remains failed, late or mismatched records are reviewable, and duplicate references raise warnings.
8. Review transaction history, risk alerts and daily/monthly dashboard totals. Risk is independent of payment completion.
9. Report suspicious activity for human review. Reports are not confirmed fraud findings. Mark alerts read when reviewed.

```mermaid
flowchart TD
  A[Register merchant] --> B[Create pending order]
  B --> C[Show demo-only QR]
  C --> D{Demo payment simulation}
  D -->|No record / missing claim| E[NOT_FOUND; remain unpaid]
  D -->|Pending or failed| F[Pending or failed; remain unpaid]
  D -->|Successful trusted record| G{Verify merchant, order, amount, receiver, time, reference}
  G -->|All match| H[VERIFIED; order PAID]
  G -->|Mismatch, duplicate or late| I[Review status and merchant alert]
  H --> J[Independent risk assessment]
  I --> K[Optional merchant fraud report]
  J --> L[Dashboard and history]
  K --> L
  E --> L
  F --> L
```

