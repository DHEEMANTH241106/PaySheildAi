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