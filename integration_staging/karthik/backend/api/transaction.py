from fastapi import APIRouter, HTTPException
from backend.schemas.transaction import TransactionRequest, TransactionAssessmentResponse, AssessmentDetails
from backend.services.transaction.config import logger
from backend.services.transaction.sender_profile import SenderProfileService, ReceiverProfileService
from backend.services.transaction.intelligence_adapter import IntelligenceAdapter
from backend.services.transaction.assessment import RiskAssessmentService

router = APIRouter(prefix="/api/v1/transactions", tags=["transactions"])

# Initialize services
sender_service = SenderProfileService()
receiver_service = ReceiverProfileService()
intelligence_service = IntelligenceAdapter()
assessment_service = RiskAssessmentService()

@router.post("/assess", response_model=TransactionAssessmentResponse)
async def assess_transaction(request: TransactionRequest):
    logger.info(f"Received assessment request for transaction_id={request.transaction_id}, sender={request.sender_id}")

    try:
        # Get sender profile
        sender_profile = sender_service.get_sender_profile(request.sender_id)

        # Get receiver risk
        receiver_risk = receiver_service.get_receiver_risk(request.receiver_upi_id)

        # Get intelligence
        intelligence = intelligence_service.get_fraud_intelligence(request.receiver_upi_id)

        # Run assessment
        assessment = assessment_service.assess(
            sender_profile,
            receiver_risk,
            intelligence,
            request.model_dump()
        )

        # Build response
        response = TransactionAssessmentResponse(
            transaction_id=request.transaction_id,
            risk_level=assessment["risk_level"],
            risk_score=assessment["risk_score"],
            reasons=assessment["reasons"],
            recommended_action=assessment["recommended_action"],
            details=AssessmentDetails(
                sender_risk_score=float(assessment["risk_score"] * 0.4),
                receiver_risk_score=float(assessment["risk_score"] * 0.6),
                new_beneficiary=request.receiver_upi_id not in sender_profile.get('known_receivers', []),
                intelligence_status=intelligence["status"],
                assessment_method=assessment["method"],
                history_availability="SUFFICIENT",
                model_version="rf-v1"
            )
        )

        logger.info(f"Assessment completed for {request.transaction_id}. Risk: {response.risk_level}")
        return response

    except Exception as e:
        logger.error(f"Error assessing transaction {request.transaction_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/health")
async def health_check():
    return {"status": "ok", "module": "transaction_detection"}
