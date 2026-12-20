# PayShield AI

PayShield AI is a standalone security-layer demonstration for UPI fraud detection. It does not initiate transfers or process real payments.

## Mobile app

The Expo React Native app is in [frontend/](./frontend/README.md).

```powershell
cd frontend
npm install
npm start
```

For Android emulator testing, the default backend address is `http://10.0.2.2:8000`. When using Expo Go on a physical phone, keep the phone and computer on the same Wi-Fi; the app detects the Expo LAN host for its backend URL. You can override it in the app's Settings screen if needed.

## FastAPI backend

```powershell
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

The API documentation is available at `http://127.0.0.1:8000/docs` when the backend is running.

## Synthetic model and screenshot demos

The transaction training data is generated locally and labelled synthetic; it is not evidence of real UPI fraud. From the repository root, install the backend dependencies and generate/evaluate the model:

```powershell
py -3.12 -m venv .venv312
Set-Location backend
..\.venv312\Scripts\python.exe -m pip install -r requirements.txt
..\.venv312\Scripts\python.exe -m scripts.generate_synthetic_transaction_dataset --rows 10000 --seed 20261219
..\.venv312\Scripts\python.exe -m scripts.train_transaction_model
..\.venv312\Scripts\python.exe -m scripts.generate_synthetic_screenshot_dataset
```

The model metrics and selected model are saved under `backend/ml/transaction/artifacts/`. They measure only the synthetic demonstration dataset. Screenshot checks keep the existing OCR, image-security and trusted-demo-record comparison; no screenshot classifier is trained, so no classifier metrics are claimed. For OCR on Windows, install the Tesseract executable (in addition to the Python requirements) with:

```powershell
winget install --id UB-Mannheim.TesseractOCR --exact --accept-package-agreements --accept-source-agreements
```

---

## Whole Project Architecture

PayShield AI is structured as a three-tier demonstration security layer (**React Native Expo Frontend** → **FastAPI Backend & ML/OCR Engines** → **SQLite / SQLAlchemy Shared Database**) where all four fraud-detection modules share intelligence through a unified `FraudIntelligenceService`.

```mermaid
flowchart TD
    subgraph Mobile["Frontend (React Native Expo)"]
        M1["CommunicationScreen"]
        M2["TransactionScreen"]
        M3["ScreenshotScreen"]
        M4["MerchantScreen & UpiQrGenerator"]
        API["src/services/api.ts"]
        M1 --> API
        M2 --> API
        M3 --> API
        M4 --> API
    end

    subgraph Backend["Backend (FastAPI - backend/main.py)"]
        R1["/api/communication/*"]
        R2["/api/v1/transactions/*"]
        R3["/api/v1/merchant/verify-screenshot"]
        R4["/api/v1/merchant/* & qr-sessions"]

        C_SVC["CommunicationAnalysisEngine\n(TF-IDF + LogReg, URL & UPI)"]
        T_SVC["RiskAssessmentService\n(Sender Profile + Rules + KNN)"]
        S_SVC["Screenshot Verification\n(Tesseract OCR + OpenCV ELA + RF)"]
        M_SVC["Merchant & QR Services\n(Orders, Simulator, UTC QR, Notif Match)"]
        FI["FraudIntelligenceService\n(Shared Reputation & Flags)"]

        R1 --> C_SVC
        R2 --> T_SVC
        R3 --> S_SVC
        R4 --> M_SVC

        C_SVC <--> FI
        T_SVC <--> FI
        M_SVC --> FI
        M_SVC <--> T_SVC
    end

    subgraph Storage["Persistence & ML Artifacts"]
        DB[("SQLite (payshield.db)\n19 SQLAlchemy Tables")]
        ML_C["ml/communication/artifacts/"]
        ML_T["ml/transaction/artifacts/"]
        ML_S["ml/screenshot/artifacts/"]
    end

    API --> R1
    API --> R2
    API --> R3
    API --> R4

    FI <--> DB
    T_SVC <--> DB
    S_SVC <--> DB
    M_SVC <--> DB

    C_SVC -.-> ML_C
    T_SVC -.-> ML_T
    S_SVC -.-> ML_S
```

### Architecture Layers
- **Mobile Frontend (`frontend/src/`):**
  - `screens/AnalysisScreens.tsx` (`CommunicationScreen`, `TransactionScreen`, `ScreenshotScreen`), `screens/MerchantScreen.tsx`, and `components/UpiQrGenerator.tsx` (dynamic UPI QR with server-backed UTC countdown, `PAYMENT RECEIVED` confirmation, and opt-in notification matching).
  - `services/api.ts`, `state/AppData.tsx`, and `storage/` (AsyncStorage local history and preferences).
- **API & Routing Layer (`backend/main.py`):**
  - Core routers: `api/communication.py` (`/api/communication/*`) and `api/transaction.py` (`/api/v1/transactions/*`).
  - Merchant Protection routers (`merchant_protection/routes/`): `merchant.py`, `orders.py`, `payments.py`, `dashboard.py`, `alerts.py`, `qr_sessions.py`, plus static merchant dashboard (`/merchant`).
- **Domain Services & ML/OCR Layer (`backend/services/` & `backend/merchant_protection/services/`):**
  - **Shared Fraud Intelligence (`services/fraud_intelligence.py`):** Deduplicates and manages `UNVERIFIED`, `REPORTED`, `VALIDATED`, and `REJECTED` indicators across modules.
  - **Communication (`services/communication/`):** TF-IDF + Logistic Regression classifier, passive URL analyzer, UPI extractor, and `payment_message_extractor.py`.
  - **Transaction (`services/transaction/`):** Numeric & UPI sender history (`sender_profile.py`), deterministic rules (`risk_rules.py`), 12-feature engineering (`feature_engineering.py`), and `knn` ML scoring (`model_service.py`).
  - **Screenshot (`guna_ocr_service.py`, `guna_image_security_service.py`, `guna_screenshot_verification_service.py`):** OpenCV + Tesseract OCR (with adaptive threshold fallback for camera photos), ELA/seam/noise/metadata forensics, trusted-record & duplicate-reference checks, and `random_forest` hybrid scoring.
- **Database Layer (`backend/database/` & `backend/merchant_protection/models.py`):**
  - SQLite (`backend/payshield.db`) with 19 SQLAlchemy tables (8 core/intelligence tables + 11 merchant protection, QR session, QR audit log, and screenshot verification tables). See [documentation/DATABASE_SCHEMA.md](documentation/DATABASE_SCHEMA.md) and [documentation/README.md](documentation/README.md) for full details.