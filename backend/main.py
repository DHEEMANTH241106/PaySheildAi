import database.tables
from database.connection import engine, Base

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="PayShield AI",
    description="AI-powered integrated fraud detection system",
    version="1.0.0"
)

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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