import os
from fastapi import APIRouter, HTTPException

from backend.schemas.communication import (
    CommunicationAnalyzeRequest,
    CommunicationAnalyzeResponse,
)
from backend.services.communication.analysis_engine import CommunicationAnalysisEngine
from backend.services.communication.config import logger
from backend.services.communication.intelligence_adapter import (
    MockCommunicationIntelligenceAdapter,
    SharedDBCommunicationIntelligenceAdapter,
)

router = APIRouter(prefix="/api/communication", tags=["communication"])

_use_shared_db = os.getenv("PAYSHIELD_USE_SHARED_DB", "false").lower() == "true"
_intelligence_adapter = (
    SharedDBCommunicationIntelligenceAdapter()
    if _use_shared_db
    else MockCommunicationIntelligenceAdapter()
)
analysis_engine = CommunicationAnalysisEngine(intelligence_adapter=_intelligence_adapter)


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
