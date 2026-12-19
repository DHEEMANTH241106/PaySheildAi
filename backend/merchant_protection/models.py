"""Database tables for the standalone Merchant Protection module."""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
)
from sqlalchemy.orm import relationship

from merchant_protection.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Merchant(Base):
    __tablename__ = "merchant_protection_merchants"

    merchant_id = Column(String(36), primary_key=True)
    user_id = Column(String(100), nullable=False, unique=True, index=True)
    merchant_name = Column(String(120), nullable=False)
    shop_name = Column(String(120), nullable=False)
    email = Column(String(254), nullable=False, unique=True, index=True)
    phone_number = Column(String(24), nullable=False)
    registered_upi_id = Column(String(100), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)
    orders = relationship("merchant_protection.models.MerchantOrder", back_populates="merchant")


class MerchantOrder(Base):
    __tablename__ = "merchant_protection_orders"
    __table_args__ = (Index("ix_mp_orders_merchant_created", "merchant_id", "created_at"),)

    order_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    product_name = Column(String(160), nullable=False)
    description = Column(Text, nullable=True)
    expected_amount_paise = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    receiver_upi_id = Column(String(100), nullable=False)
    order_status = Column(String(24), nullable=False, default="PENDING", index=True)
    payment_reference = Column(String(48), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)
    merchant = relationship("Merchant", back_populates="orders")


class PaymentRecord(Base):
    __tablename__ = "merchant_protection_payments"

    payment_id = Column(String(36), primary_key=True)
    transaction_reference = Column(String(100), nullable=False, unique=True, index=True)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True, index=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    sender_id = Column(String(100), nullable=True)
    receiver_upi_id = Column(String(100), nullable=False)
    amount_paise = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    payment_status = Column(String(16), nullable=False, index=True)
    source = Column(String(40), nullable=False, default="SIMULATED_PAYMENT_RECORD")
    payment_timestamp = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class PaymentVerification(Base):
    __tablename__ = "merchant_protection_verifications"
    __table_args__ = (
        UniqueConstraint("order_id", "transaction_reference", name="uq_mp_verification_order_reference"),
        Index("ix_mp_verification_merchant_created", "merchant_id", "created_at"),
    )

    verification_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=False)
    transaction_reference = Column(String(100), nullable=False)
    verification_status = Column(String(32), nullable=False)
    amount_paise = Column(Integer, nullable=True)
    receiver_upi_id = Column(String(100), nullable=True)
    reasons = Column(Text, nullable=False, default="[]")
    source = Column(String(50), nullable=False, default="SIMULATED_PAYMENT_RECORD")
    risk_level = Column(String(12), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class MerchantAlert(Base):
    __tablename__ = "merchant_protection_alerts"
    __table_args__ = (Index("ix_mp_alerts_merchant_created", "merchant_id", "created_at"),)

    alert_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True)
    alert_type = Column(String(40), nullable=False)
    severity = Column(String(12), nullable=False, default="MEDIUM")
    message = Column(Text, nullable=False)
    deduplication_key = Column(String(180), nullable=False, unique=True)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class MerchantFraudReport(Base):
    __tablename__ = "merchant_protection_fraud_reports"

    report_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True)
    description = Column(Text, nullable=False)
    reference = Column(String(100), nullable=True)
    review_status = Column(String(24), nullable=False, default="UNREVIEWED")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class MerchantRiskAssessment(Base):
    __tablename__ = "merchant_protection_risk_assessments"

    assessment_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=False, index=True)
    transaction_reference = Column(String(100), nullable=False)
    risk_level = Column(String(12), nullable=False)
    risk_score = Column(Integer, nullable=False)
    reasons = Column(Text, nullable=False, default="[]")
    recommended_action = Column(String(24), nullable=False)
    service_reference = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class FraudIntelligenceEvent(Base):
    __tablename__ = "merchant_protection_intelligence_events"

    event_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True)
    event_type = Column(String(50), nullable=False)
    severity = Column(String(12), nullable=False)
    description = Column(Text, nullable=False)
    deduplication_key = Column(String(180), nullable=False, unique=True)
    review_status = Column(String(24), nullable=False, default="UNREVIEWED")
    submitted = Column(Boolean, nullable=False, default=False)
    attempts = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class QrPaymentSession(Base):
    __tablename__ = "merchant_qr_payment_sessions"
    __table_args__ = (
        Index("ix_qr_sessions_merchant_status", "merchant_id", "payment_status"),
    )

    session_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False, index=True)
    merchant_upi_id = Column(String(100), nullable=False)
    merchant_name = Column(String(120), nullable=True)
    amount_paise = Column(Integer, nullable=True)
    currency = Column(String(3), nullable=False, default="INR")
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True)
    order_reference = Column(String(100), nullable=True)
    transaction_reference = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    upi_uri = Column(Text, nullable=False)
    payment_status = Column(String(24), nullable=False, default="PENDING", index=True)
    transaction_id = Column(String(100), nullable=True)
    received_amount_paise = Column(Integer, nullable=True)
    payment_timestamp = Column(DateTime(timezone=True), nullable=True)
    verification_status = Column(String(32), nullable=True)
    confirmation_method = Column(String(32), nullable=True)
    notification_evidence_status = Column(String(40), nullable=True)
    expiry_reason = Column(String(40), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class QrSessionAuditLog(Base):
    __tablename__ = "merchant_qr_session_audit_logs"
    __table_args__ = (
        Index("ix_qr_audit_session_created", "session_id", "created_at"),
    )

    log_id = Column(String(36), primary_key=True)
    session_id = Column(String(36), ForeignKey("merchant_qr_payment_sessions.session_id"), nullable=False, index=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False)
    event_type = Column(String(32), nullable=False)
    confirmation_method = Column(String(32), nullable=True)
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class ScreenshotVerificationRecord(Base):
    __tablename__ = "merchant_screenshot_verifications"
    __table_args__ = (
        Index("ix_screenshot_verification_merchant_ref", "merchant_id", "transaction_reference"),
    )

    verification_id = Column(String(36), primary_key=True)
    merchant_id = Column(String(36), ForeignKey("merchant_protection_merchants.merchant_id"), nullable=False)
    order_id = Column(String(36), ForeignKey("merchant_protection_orders.order_id"), nullable=True)
    transaction_reference = Column(String(100), nullable=True)
    utr = Column(String(100), nullable=True)
    image_sha256 = Column(String(64), nullable=False)
    verification_status = Column(String(24), nullable=False)
    risk_score = Column(Integer, nullable=True)
    reasons = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

