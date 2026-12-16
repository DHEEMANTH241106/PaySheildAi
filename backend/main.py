from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.verification import api_router, router as verification_router
from services.database_service import init_db
from services.upload_service import cleanup_expired_files, ensure_upload_dirs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_upload_dirs()
    init_db()
    cleanup_expired_files()
    yield


app = FastAPI(title="PayShield API", lifespan=lifespan)

app.include_router(verification_router)
app.include_router(api_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to PayShield API",
        "status": "Running",
    }
