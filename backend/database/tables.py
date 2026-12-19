###USERS Table
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.sql import func

from database.connection import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(100), nullable=False)

    email = Column(String(150), unique=True, index=True)

    upi_id = Column(String(150), unique=True, index=True, nullable=True)

    password_hash = Column(String(255), nullable=True)

    role = Column(String(30), nullable=False, default="user")

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


###Transactions table
class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)

    transaction_ref = Column(String(100), unique=True, index=True)

    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    receiver_upi_id = Column(String(150), nullable=False)

    amount = Column(Float, nullable=False)

    transaction_type = Column(String(30), default="P2P")

    transaction_status = Column(String(30), default="PENDING")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

###Receiver Risk Profiles table
class ReceiverRiskProfile(Base):
    __tablename__ = "receiver_risk_profiles"

    id = Column(Integer, primary_key=True, index=True)

    receiver_upi_id = Column(String(150), unique=True, index=True)

    risk_score = Column(Float, default=0)

    total_reports = Column(Integer, default=0)

    validated_reports = Column(Integer, default=0)

    last_updated = Column(DateTime(timezone=True), onupdate=func.now())

###Communication Flags table
class CommunicationFlag(Base):
    __tablename__ = "communication_flags"
    __table_args__ = (
        Index(
            "uq_communication_flags_analysis_indicator",
            "analysis_id",
            "indicator_key",
            unique=True,
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    message_text = Column(Text, nullable=True)

    suspicious_upi_id = Column(String(150), index=True)

    suspicious_url = Column(Text, nullable=True)

    analysis_id = Column(String(64), nullable=True)

    indicator_key = Column(String(64), nullable=True)

    risk_score = Column(Float, default=0)

    risk_level = Column(String(20))

    evidence_status = Column(String(30), default="UNVERIFIED")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

###Fraud Reports table
class FraudReport(Base):
    __tablename__ = "fraud_reports"

    id = Column(Integer, primary_key=True, index=True)

    reported_upi_id = Column(String(150), nullable=False, index=True)

    report_description = Column(Text)

    evidence_reference = Column(String(255))

    review_status = Column(String(30), default="PENDING")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

#### Payment Records table
class PaymentRecord(Base):
    __tablename__ = "payment_records"

    id = Column(Integer, primary_key=True, index=True)

    transaction_ref = Column(String(100), unique=True, index=True)

    payer_upi_id = Column(String(150))

    receiver_upi_id = Column(String(150), nullable=False)

    amount = Column(Float, nullable=False)

    payment_status = Column(String(30), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

###Merchant Orders table
class MerchantOrder(Base):
    __tablename__ = "merchant_orders"

    id = Column(Integer, primary_key=True, index=True)

    merchant_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    order_ref = Column(String(100), unique=True, index=True)

    amount = Column(Float, nullable=False)

    receiver_upi_id = Column(String(150), nullable=False)

    order_status = Column(String(30), default="PENDING")

    created_at = Column(DateTime(timezone=True), server_default=func.now())


###Risk Assessments table
class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, index=True)

    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)

    source_module = Column(String(50), nullable=False)

    risk_score = Column(Float, nullable=False)

    risk_level = Column(String(20), nullable=False)

    reasons = Column(Text)

    recommended_action = Column(String(50))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

