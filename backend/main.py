import os
import sys

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from backend.api.transaction import router as transaction_router
from backend.api.communication import router as communication_router

app = FastAPI(title="PayShield AI - Fraud Detection Backend")

app.include_router(transaction_router)
app.include_router(communication_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
