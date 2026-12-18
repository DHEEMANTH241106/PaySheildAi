from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from pydantic import field_validator
import re

class TransactionRequest(BaseModel):
    transaction_id: str
    sender_id: str
    receiver_upi_id: str
    amount: float = Field(gt=0)
    currency: str = "INR"
    transaction_type: str = "P2P"
    timestamp: datetime
    payment_purpose: Optional[str] = "personal_transfer"

    @field_validator("receiver_upi_id")
    @classmethod
    def validate_receiver_upi(cls, value):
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

class TransactionAssessmentResponse(BaseModel):
    transaction_id: str
    risk_level: str
    risk_score: int
    reasons: List[str]
    recommended_action: str
    source_module: str = "transaction_detection"
    details: Optional[AssessmentDetails] = None
