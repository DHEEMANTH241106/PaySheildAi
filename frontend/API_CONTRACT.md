# PayShield AI — Frontend to FastAPI Backend Contract

Base URL is configured via `VITE_API_BASE_URL` (default: `http://localhost:8000`) or via the in-app **FastAPI Connection** modal.

## Mode Behavior
- **Auto (Default)**: Calls the team's `/api/v1/...` FastAPI endpoints (matching `documentation/FINAL_API_CONTRACTS.md`) with a 3.5s timeout; if the backend is offline, seamlessly falls back to the client-side demo engine.
- **Live Only**: Enforces real FastAPI calls and surfaces network errors directly.
- **Local Demo**: Uses only client-side simulation.

---

## Endpoints Connected in `src/services/api.js`

- **Health Check:** `GET /health`
- **Transaction Fraud Detection:** `POST /api/v1/transaction/analyze`
- **Communication / Scam Detection:** `POST /api/v1/communication/analyze`
- **QR & UPI Risk Analysis:** `POST /api/v1/qr/analyze`
- **Merchant Dynamic Single-Use QR:**
  - `POST /api/v1/merchant/orders`
  - `POST /api/v1/merchant/orders/{order_id}/verify`
- **Transactions & Alerts:**
  - `GET /api/v1/merchant/transactions/{user_id}`
  - `GET /api/v1/alerts?user_id={user_id}`
  - `GET /api/v1/auth/demo-users`
