"""Pydantic request and response schemas."""
import re
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MerchantCreate(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    merchant_name: str = Field(min_length=2, max_length=120)
    shop_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    phone_number: str = Field(min_length=7, max_length=24)
    registered_upi_id: str = Field(min_length=3, max_length=100)

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, value):
        if not re.fullmatch(r"\+?[0-9][0-9\s-]{6,22}", value):
            raise ValueError("Enter a valid phone number")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value.lower()

    @field_validator("registered_upi_id")
    @classmethod
    def valid_upi_syntax(cls, value):
        if not re.fullmatch(r"[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}", value):
            raise ValueError("Enter a UPI-like ID such as demo@upi")
        return value


class MerchantPatch(BaseModel):
    merchant_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    shop_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, min_length=5, max_length=254)
    phone_number: Optional[str] = Field(default=None, min_length=7, max_length=24)

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, value):
        if value is not None and not re.fullmatch(r"\+?[0-9][0-9\s-]{6,22}", value):
            raise ValueError("Enter a valid phone number")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        if value is not None and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Enter a valid email address")
        return value.lower() if value is not None else None


class MerchantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    merchant_id: str
    user_id: str
    merchant_name: str
    shop_name: str
    email: str
    phone_number: str
    registered_upi_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class OrderCreate(BaseModel):
    product_name: str = Field(min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=2000)
    amount_paise: int = Field(gt=0, le=100_000_000)


class OrderRead(BaseModel):
    order_id: str
    merchant_id: str
    product_name: str
    description: Optional[str]
    expected_amount_paise: int
    currency: str
    receiver_upi_id: str
    order_status: str
    payment_reference: str
    created_at: datetime
    expires_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VerifyRequest(BaseModel):
    transaction_reference: str = Field(min_length=1, max_length=100)


class SimulatePaymentRequest(BaseModel):
    order_id: str = Field(min_length=1, max_length=36)
    scenario: str = Field(default="SUCCESS", pattern="^(SUCCESS|PENDING|FAILED|INCORRECT_AMOUNT|INCORRECT_RECEIVER|MISSING|DUPLICATE|PREVIOUSLY_USED|HIGH_RISK)$")
    transaction_reference: Optional[str] = Field(default=None, max_length=100)
    amount_paise: Optional[int] = Field(default=None, gt=0, le=100_000_000)


class FraudReportRequest(BaseModel):
    description: str = Field(min_length=5, max_length=2000)
    order_id: Optional[str] = Field(default=None, max_length=36)
    transaction_reference: Optional[str] = Field(default=None, max_length=100)
    suspicious_upi_id: Optional[str] = Field(default=None, min_length=3, max_length=100)

    @field_validator("suspicious_upi_id")
    @classmethod
    def valid_suspicious_upi(cls, value):
        if value is not None:
            value = value.strip()
            if not re.fullmatch(r"[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}", value):
                raise ValueError("Enter a valid suspicious UPI ID")
        return value

class OrdersPage(BaseModel):
    items: List[OrderRead]
    page: int
    page_size: int
    total: int


class VerificationRead(BaseModel):
    verification_id: str
    order_id: str
    transaction_reference: str
    verification_status: str
    amount_paise: Optional[int]
    receiver_upi_id: Optional[str]
    risk_level: Optional[str]
    risk_reasons: List[str] = Field(default_factory=list)
    reasons: List[str]
    order_status: str
    source: str


class PaymentStatusRead(BaseModel):
    order_id: str
    verification_status: str
    transaction_reference: Optional[str]


class SimulatePaymentRead(BaseModel):
    created: bool
    scenario: str
    transaction_reference: Optional[str]
    payment_status: Optional[str] = None
    amount_paise: Optional[int] = None
    receiver_upi_id: Optional[str] = None
    source: Optional[str] = None


class QrSessionCreate(BaseModel):
    merchant_upi_id: str = Field(min_length=3, max_length=100)
    merchant_name: Optional[str] = Field(default=None, max_length=120)
    amount_paise: Optional[int] = Field(default=None, gt=0, le=100_000_000)
    order_id: Optional[str] = Field(default=None, max_length=36)
    order_reference: Optional[str] = Field(default=None, max_length=100)
    transaction_reference: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = Field(default=None, max_length=2000)
    validity_minutes: int = Field(default=5, ge=1, le=1440)
    validity_seconds: Optional[int] = Field(default=None, ge=30, le=86340)
    currency: str = Field(default="INR", min_length=3, max_length=3)

    @field_validator("merchant_upi_id")
    @classmethod
    def valid_upi(cls, value):
        if not re.fullmatch(r"[A-Za-z0-9._-]{2,100}@[A-Za-z0-9.-]{2,50}", value):
            raise ValueError("Enter a valid merchant UPI ID")
        return value.lower()


class QrSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_id: str
    merchant_upi_id: str
    merchant_name: Optional[str]
    amount_paise: Optional[int]
    currency: str
    order_id: Optional[str]
    order_reference: Optional[str]
    transaction_reference: Optional[str]
    upi_uri: str
    payment_status: str
    transaction_id: Optional[str]
    received_amount_paise: Optional[int]
    payment_timestamp: Optional[datetime]
    verification_status: Optional[str]
    confirmation_method: Optional[str] = None
    notification_evidence_status: Optional[str] = None
    expiry_reason: Optional[str] = None
    created_at: datetime
    expires_at: datetime


class QrNotificationVerifyRequest(BaseModel):
    notification_text: str = Field(min_length=5, max_length=2000)


class TransactionRead(BaseModel):
    order_id: str
    transaction_reference: str
    expected_amount_paise: int
    received_amount_paise: Optional[int]
    payment_status: str
    verification_status: str
    risk_level: Optional[str]
    date_time: datetime


class AlertRead(BaseModel):
    alert_id: str
    order_id: Optional[str]
    alert_type: str
    severity: str
    message: str
    is_read: bool
    created_at: datetime


class TransactionsPage(BaseModel):
    items: List[TransactionRead]
    page: int
    page_size: int
    total: int


class DashboardSummary(BaseModel):
    date: str
    verified_amount_paise: int


class DashboardMonthlySummary(BaseModel):
    month: str
    verified_amount_paise: int


class DashboardRead(BaseModel):
    merchant_name: str
    shop_name: str
    total_orders: int
    verified_payments: int
    pending_payments: int
    failed_payments: int
    unverified_claims: int
    suspicious_claims: int
    total_verified_amount_paise: int
    fraud_alerts: int
    daily_summary: DashboardSummary
    monthly_summary: DashboardMonthlySummary
    recent_transactions: List[TransactionRead]
    recent_alerts: List[AlertRead]


class AlertsPage(BaseModel):
    items: List[AlertRead]
    page: int
    page_size: int
    total: int


class AlertReadResult(BaseModel):
    alert_id: str
    is_read: bool


class FraudReportRead(BaseModel):
    report_id: str
    review_status: str
    created_at: datetime


class RetryEventsRead(BaseModel):
    attempted: int
    submitted: int

