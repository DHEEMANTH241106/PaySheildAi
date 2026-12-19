import database.tables
import merchant_protection.models

from pathlib import Path
from database.connection import initialize_database
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.transaction import router as transaction_router
from api.communication import router as communication_router
from merchant_protection.config import ALLOWED_ORIGINS
from merchant_protection.routes import alerts, dashboard, merchant, orders, payments, qr_sessions

app = FastAPI(
    title="PayShield AI",
    description="AI-powered integrated fraud detection system",
    version="1.0.0"
)

initialize_database()

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(set(["http://localhost:5173", *ALLOWED_ORIGINS])),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transaction_router)
app.include_router(communication_router)
app.include_router(merchant.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(dashboard.router)
app.include_router(alerts.router)
app.include_router(qr_sessions.router)

STATIC_DIR = Path(__file__).resolve().parent / "merchant_protection" / "static"

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home():
    return {
        "message": "Welcome to PayShield AI",
        "status": "Backend Running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "project": "PayShield AI"
    }


@app.get("/merchant", include_in_schema=False)
def merchant_frontend():
    return FileResponse(STATIC_DIR / "index.html")
