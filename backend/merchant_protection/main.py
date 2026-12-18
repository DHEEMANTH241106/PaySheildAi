"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from merchant_protection.config import ALLOWED_ORIGINS
from merchant_protection.database import Base, engine
from merchant_protection import models  # Register ORM tables before create_all.
from merchant_protection.middleware import SimpleRateLimitMiddleware
from merchant_protection.routes import alerts, dashboard, merchant, orders, payments


@asynccontextmanager
async def lifespan(application):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="PayShield AI â€“ Merchant Protection",
    description="Local-only merchant order and simulated payment verification APIs. No real money is processed.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(SimpleRateLimitMiddleware, requests_per_minute=120)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "X-Merchant-ID"],
)

app.include_router(merchant.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(dashboard.router)
app.include_router(alerts.router)

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "merchant-protection"}


@app.get("/merchant", include_in_schema=False)
def merchant_frontend():
    return FileResponse(STATIC_DIR / "index.html")

