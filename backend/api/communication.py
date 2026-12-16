from fastapi import APIRouter, HTTPException

from backend.schemas.communication import (
    CommunicationAnalyzeRequest,
    CommunicationAnalyzeResponse,
)
from backend.services.communication.analysis_engine import CommunicationAnalysisEngine
from backend.services.communication.config import logger

router = APIRouter(prefix="/api/communication", tags=["communication"])

analysis_engine = CommunicationAnalysisEngine()


@router.post("/analyze", response_model=CommunicationAnalyzeResponse)
async def analyze_communication(request: CommunicationAnalyzeRequest):
    logger.info(f"Received communication analysis request (length={len(request.message)})")
    try:
        result = analysis_engine.analyze_message(request.message)
        return CommunicationAnalyzeResponse(**result)
    except Exception as exc:
        logger.error(f"Error analyzing communication message: {type(exc).__name__}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "module": "communication_detection",
        "model_loaded": analysis_engine.classifier.model_loaded,
    }
