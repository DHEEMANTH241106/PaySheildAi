# PayShield AI: Setup and Execution Guide

PayShield AI is a standalone security-layer demonstration for UPI fraud detection. This project consists of a FastAPI backend and a React Native Expo frontend.

## Prerequisites

- **Python 3.12+**
- **Node.js (LTS)**
- **Tesseract OCR Engine** (for screenshot verification)

### Install Tesseract OCR
Install the Tesseract executable to enable OCR capabilities:
```powershell
winget install --id UB-Mannheim.TesseractOCR --exact --accept-package-agreements --accept-source-agreements
```

---

## 1. Backend Setup

The backend utilizes SQLite and requires dependency installation and synthetic dataset generation.

```powershell
# Navigate to the backend directory
cd backend

# Create and activate a virtual environment
py -3.12 -m venv .venv312
.venv312\Scripts\activate

# Install requirements
pip install -r requirements.txt

# Generate synthetic transaction data (10,000 rows)
python -m scripts.generate_synthetic_transaction_dataset --rows 10000 --seed 20261219

# Train the transaction classification model
python -m scripts.train_transaction_model

# Generate synthetic screenshot training data
python -m scripts.generate_synthetic_screenshot_dataset
```

### Running the Backend
```powershell
# Run the FastAPI server
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```
API documentation is available at `http://127.0.0.1:8000/docs`.

---

## 2. Frontend Setup

The mobile application is built with React Native and Expo.

```powershell
# Navigate to the frontend directory
cd frontend

# Install dependencies
npm install

# Start the Expo development server
npm start
```

### Connectivity
- **Android Emulator:** The app connects to `http://10.0.2.2:8000` by default.
- **Physical Phone:** Ensure your device and computer are on the same Wi-Fi network. Expo Go will automatically detect the LAN host. If connection issues persist, manually override the backend URL in the app's **Settings** screen.

---

## 3. Architecture Overview

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend API** | FastAPI | Core engine, database management, & fraud logic |
| **Fraud Logic** | SQLAlchemy / Scikit-Learn | Rule-based assessment & ML inference |
| **Screenshot Security** | Tesseract / ELA | Image tampering & OCR analysis |
| **Mobile App** | React Native Expo | Merchant dashboard & Dynamic QR generator |

---

## 4. Troubleshooting
- **Missing modules:** Ensure you are in the correct directory and your virtual environment (`.venv312`) is active before running Python commands.
- **Database errors:** The database is initialized automatically on startup. If you need to reset, ensure the `backend/merchant_protection.db` or related SQLite files are cleared while the server is stopped.
- **QR Expiration:** If the QR session appears to expire instantly, verify that your machine's system time is synchronized with UTC and that you are not experiencing significant clock drift.
