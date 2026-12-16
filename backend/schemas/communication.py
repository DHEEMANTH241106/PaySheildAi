from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from backend.services.communication.config import MAX_MESSAGE_LENGTH


class CommunicationAnalyzeRequest(BaseModel):
    message: str = Field(
        ...,
        description="User-submitted SMS, WhatsApp, or payment communication text.",
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Message cannot be empty or whitespace-only.")
        if len(value) > MAX_MESSAGE_LENGTH:
            raise ValueError(
                f"Message exceeds maximum allowed length of {MAX_MESSAGE_LENGTH} characters."
            )
        return value


class MLAssessmentDetails(BaseModel):
    model_loaded: bool
    predicted_category: str
    suspicious_probability: float
    confidence: float
    note: str


class UPIReputationDetail(BaseModel):
    upi_id: str
    status: str
    validated_reports: int
    unverified_reports: int
    source: str


class URLAnalysisDetail(BaseModel):
    url: str
    hostname: str
    is_suspicious: bool
    characteristics: List[str]
    reasons: List[str]


class CommunicationAnalysisDetails(BaseModel):
    ml_assessment: MLAssessmentDetails
    upi_reputations: List[UPIReputationDetail]
    url_analyses: List[URLAnalysisDetail]


class CommunicationAnalyzeResponse(BaseModel):
    analysis_id: str
    message_status: str
    risk_level: str
    risk_score: int
    extracted_upi_ids: List[str]
    extracted_urls: List[str]
    risk_reasons: List[str]
    recommended_action: str
    fraud_intelligence_status: str
    source_module: str = "communication_detection"
    details: Optional[CommunicationAnalysisDetails] = None
