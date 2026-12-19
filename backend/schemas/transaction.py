from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import List, Optional
import re

from schemas.fraud_intelligence import FraudIntelligenceSignal


class TransactionRequest(BaseModel):
    transaction_id: str = Field(min_length=1, max_length=100)
    sender_id: str = Field(min_length=1, max_length=150)
    receiver_upi_id: str = Field(min_length=3, max_length=150)
    amount: float = Field(gt=0)
    currency: str = "INR"
    transaction_type: str = "P2P"
    timestamp: datetime
    payment_purpose: Optional[str] = "personal_transfer"
    location_metadata: Optional[str] = Field(default=None, max_length=200)

    @field_validator("sender_id")
    @classmethod
    def validate_sender_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Enter a sender UPI ID or numeric sender ID.")
        if normalized.isdigit():
            return normalized
        if re.fullmatch(r"[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}", normalized):
            return normalized.lower()
        raise ValueError("Enter a valid sender UPI ID or numeric sender ID.")

    @field_validator("receiver_upi_id")
    @classmethod
    def validate_receiver_upi(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}", value):
            raise ValueError("Enter a valid UPI-like receiver ID")
        return value.lower()


class AssessmentDetails(BaseModel):
    sender_risk_score: float
    receiver_risk_score: float
    new_beneficiary: bool
    intelligence_status: str
    assessment_method: str
    history_availability: str
    model_version: str
    fraud_prediction: Optional[bool] = None
    fraud_probability: Optional[float] = None
    model_name: Optional[str] = None
    intelligence_indicators: List[FraudIntelligenceSignal] = Field(default_factory=list)

class TransactionAssessmentResponse(BaseModel):
    transaction_id: str
    risk_level: str
    risk_score: int
    reasons: List[str]
    recommended_action: str
    source_module: str = "transaction_detection"
    details: Optional[AssessmentDetails] = None
