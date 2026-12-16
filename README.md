# PayShield AI — Merchant Protection

A standalone, locally deployable FastAPI module for merchant profiles, orders, demo QR codes, trusted-record payment verification, alerts, and a merchant dashboard. It processes **no real money** and does not connect to banks or live UPI.

## Scope and stack

This repository implements Dileep's Merchant Protection module and integration interfaces for the other PayShield AI modules. Guna's verification, Karthik's risk scoring, and Dheemanth's shared intelligence service use configurable HTTP adapters or clearly labelled local mocks. The browser demo is plain HTML, CSS, and JavaScript.

Python, FastAPI, Pydantic, SQLAlchemy, SQLite, HTTPX, qrcode/Pillow, pytest.

## Windows PowerShell setup

From `E:\PaySheildAi`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
Set-Location merchant_protection
python -m scripts.init_db
python -m scripts.seed_data
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open the browser demo at <http://localhost:8000/merchant>, Swagger at <http://localhost:8000/docs>, and health at <http://localhost:8000/health>. `X-Merchant-ID` is the local demo identity header. To list seeded merchant IDs in a second PowerShell window:

```powershell
python -c "from app.database import SessionLocal; from app.models import Merchant; db=SessionLocal(); [print(m.merchant_id, m.shop_name) for m in db.query(Merchant).all()]; db.close()"
```

The database is created on first app start and is retained across restarts. No startup code drops or clears tables. A relative `DATABASE_URL` in `.env` is resolved from the backend working directory. The supplied `.env.example` uses a local SQLite database.

Run tests from `merchant_protection`:

```powershell
python -m pytest -q
python -m pytest --cov=app --cov-report=term-missing
```

The separate seed script is idempotent and uses fictional names, UPI-like IDs, and demo transaction references. To initialize only an empty schema, start the app; schema creation is safe and nondestructive.

## Typical demonstration

1. Register a profile in the console, or connect with an ID from seed data.
2. Create an order. Amount input is converted to integer paise.
3. Show its order QR. Its payload is `PAYSHIELD-DEMO|NO-REAL-MONEY`, not a UPI payment URI.
4. Choose a simulator case such as `SUCCESS`, `INCORRECT_AMOUNT`, or `HIGH_RISK`.
5. Verify the returned transaction reference. Only a server-side trusted demo record can cause an order to become `PAID`.
6. Review history, alerts, and the dashboard; export the merchant's own CSV or file a report.

## Project map

```text
merchant_protection/
  app/
    main.py, config.py, database.py, models.py, schemas.py
    routes/          merchant, orders, payments, dashboard, alerts
    services/        payment verification, QR, alert/intelligence helpers
    integrations/    verification, risk, fraud-intelligence adapters
    mocks/           deterministic offline adapters for all three integrations
    static/          standalone merchant console
  scripts/init_db.py, seed_data.py
  tests/             isolated API and business-rule tests
docs/                 API, schema, workflow, integration, security and test docs
requirements.txt
.env.example
```

## Configuration and troubleshooting

Set service URLs in `.env` to replace mocks: `VERIFICATION_SERVICE_URL`, `RISK_SERVICE_URL`, `FRAUD_INTELLIGENCE_URL`. Demo scenarios can be switched off with `DEMO_MODE=false`; order expiry is controlled by `ORDER_EXPIRY_MINUTES`. Allowed browser origins are the comma-separated `ALLOWED_ORIGINS`.

- **`ModuleNotFoundError: app`**: run Uvicorn after changing directory to `merchant_protection`.
- **Address already in use**: stop the other local service or choose another `--port`.
- **PowerShell activation is blocked**: use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
- **Merchant API says 401**: send the registered `merchant_id` as `X-Merchant-ID`.
- **No payment found**: a screenshot or reference string is not a payment. Create a demo record with the simulator, then verify its returned reference.
- **SQLite file location**: relative paths are based on the directory where Uvicorn starts; use an absolute SQLite URL for a fixed location.

## Further reading

See `docs/API_DOCUMENTATION.md`, `DATABASE_SCHEMA.md`, `INTEGRATION_GUIDE.md`, `MERCHANT_WORKFLOW.md`, `SECURITY_AND_PRIVACY.md`, `TEST_REPORT.md`, and `UPI_PROVIDER_INTEGRATION.md`.
