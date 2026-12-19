
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from database.connection import get_db
from schemas.transaction import (
    TransactionRequest,
    TransactionAssessmentResponse,
    AssessmentDetails
)
from services.transaction.config import logger
from services.transaction.sender_profile import (
    SenderProfileService,
    ReceiverProfileService
)
from services.transaction.intelligence_adapter import IntelligenceAdapter
from services.transaction.assessment import RiskAssessmentService


router = APIRouter(
    prefix="/api/v1/transactions",
    tags=["transactions"]
)

sender_service = SenderProfileService()
receiver_service = ReceiverProfileService()
intelligence_service = IntelligenceAdapter()
assessment_service = RiskAssessmentService()


@router.post("/assess", response_model=TransactionAssessmentResponse)
async def assess_transaction(
    request: TransactionRequest,
    db: Session = Depends(get_db)
):
    logger.info(
        f"Received assessment request: {request.transaction_id}"
    )

    try:
        # 1. Retrieve sender profile
        sender_profile = sender_service.get_sender_profile(
            db, request.sender_id
        )

        # 2. Retrieve receiver risk profile
        receiver_risk = receiver_service.get_receiver_risk(
            db, request.receiver_upi_id
        )

        # 3. Retrieve database-backed fraud intelligence
        intelligence = intelligence_service.get_fraud_intelligence(
            db,
            request.receiver_upi_id
        )

        # 4. Perform hybrid risk assessment
        assessment = assessment_service.assess(
            sender_profile,
            receiver_risk,
            intelligence,
            request.model_dump()
        )

        # 5. Construct API response
        response = TransactionAssessmentResponse(
            transaction_id=request.transaction_id,
            risk_level=assessment["risk_level"],
            risk_score=assessment["risk_score"],
            reasons=assessment["reasons"],
            recommended_action=assessment["recommended_action"],
            source_module="transaction_detection",
            details=AssessmentDetails(
                sender_risk_score=float(
                    assessment["sender_risk_score"]
                ),
                receiver_risk_score=float(
                    assessment["receiver_risk_score"]
                ),
                new_beneficiary=(
                    request.receiver_upi_id.strip().lower()
                    not in {r.strip().lower() for r in sender_profile.get("known_receivers", [])}
                ),
                intelligence_status=intelligence["status"],
                assessment_method=assessment["method"],
                history_availability=sender_profile[
                    "history_availability"
                ],
                model_version=assessment.get("model_name") or "RULES_ONLY",
                fraud_prediction=assessment.get("fraud_prediction"),
                fraud_probability=assessment.get("ml_probability"),
                model_name=assessment.get("model_name"),
                intelligence_indicators=intelligence.get("signals", []),
            )
        )

        logger.info(
            f"Assessment completed: {request.transaction_id}, "
            f"risk={response.risk_level}"
        )

        return response

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        logger.exception(
            f"Transaction assessment failed: {request.transaction_id}"
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "module": "transaction_detection"
    }
