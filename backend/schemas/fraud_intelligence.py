from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

EvidenceStatus = Literal["UNVERIFIED", "REPORTED", "VALIDATED", "REJECTED"]


class FraudIndicator(BaseModel):
    indicator_type: Literal["UPI", "URL"]
    value: str = Field(min_length=1)

    @field_validator("value")
    @classmethod
    def normalize_value(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Indicator value cannot be empty.")
        return normalized


class IndicatorSubmission(BaseModel):
    analysis_id: str = Field(min_length=1, max_length=64)
    indicators: List[FraudIndicator]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    risk_score: int = Field(ge=0, le=100)
    lifecycle_status: Literal["UNVERIFIED"] = "UNVERIFIED"


class FraudIntelligenceSignal(BaseModel):
    flag_id: int
    analysis_id: Optional[str] = None
    indicator_type: Literal["UPI", "URL"]
    indicator_value: str
    risk_score: float
    risk_level: Optional[str] = None
    evidence_status: EvidenceStatus


class FraudIntelligenceResult(BaseModel):
    status: Literal["AVAILABLE", "UNAVAILABLE"]
    signals: List[FraudIntelligenceSignal] = Field(default_factory=list)
    validated_reports: int = 0
    verified_reports: int = 0
    reported_reports: int = 0
    unverified_reports: int = 0
