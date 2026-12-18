from services.transaction.assessment import RiskAssessmentService


def _sender_profile(history_count=0, avg_amount=0, known_receivers=None, velocity=0):
    return {
        "sender_id": "1",
        "avg_amount": avg_amount,
        "recent_velocity": velocity,
        "history_count": history_count,
        "is_new_user": history_count == 0,
        "known_receivers": known_receivers or [],
        "history_availability": "AVAILABLE" if history_count else "NO_HISTORY",
    }


def _receiver_risk():
    return {
        "receiver_upi_id": "merchant@upi",
        "reputation_status": "NO_KNOWN_ADVERSE_EVIDENCE",
        "fraud_report_count": 0,
        "validated_reports": 0,
        "risk_score": 0,
    }


def _intelligence(status="AVAILABLE"):
    return {
        "status": status,
        "signals": [],
        "validated_reports": 0,
        "verified_reports": 0,
        "reported_reports": 0,
        "unverified_reports": 0,
    }


def _transaction(amount=100):
    return {
        "transaction_id": "TXN-TEST",
        "receiver_upi_id": "merchant@upi",
        "amount": amount,
        "transaction_type": "P2P",
        "timestamp": "2026-12-18T11:00:00+05:30",
    }


def test_large_first_transaction_is_not_declared_fraud():
    service = RiskAssessmentService()
    service.model_service = type("NoModel", (), {"predict": lambda self, features: None})()

    result = service.assess(
        _sender_profile(),
        _receiver_risk(),
        _intelligence(),
        _transaction(amount=5000),
    )

    assert result["risk_score"] <= 29
    assert result["risk_level"] == "LOW"
    assert "Sender history is limited" in " ".join(result["reasons"])
    assert "New beneficiary detected" in result["reasons"]


def test_standalone_ml_confidence_is_capped_without_corroboration():
    service = RiskAssessmentService()
    service.model_service = type(
        "HighConfidenceModel",
        (),
        {"predict": lambda self, features: {"model_loaded": True, "probability": 0.95}},
    )()

    result = service.assess(
        _sender_profile(),
        _receiver_risk(),
        _intelligence(),
        _transaction(amount=100),
    )

    assert result["risk_score"] == 55
    assert result["risk_level"] == "MEDIUM"
    assert any("not sufficient for a high-risk classification" in reason for reason in result["reasons"])


def test_unavailable_intelligence_is_verification_uncertainty_not_fraud():
    service = RiskAssessmentService()
    service.model_service = type("NoModel", (), {"predict": lambda self, features: None})()

    result = service.assess(
        _sender_profile(),
        _receiver_risk(),
        _intelligence("UNAVAILABLE"),
        _transaction(amount=100),
    )

    assert result["risk_level"] == "LOW"
    assert result["recommended_action"] == "WARN_AND_VERIFY"
    assert any("intelligence is unavailable" in reason for reason in result["reasons"])


def test_established_history_keeps_large_amount_as_a_contextual_signal():
    service = RiskAssessmentService()
    service.model_service = type("NoModel", (), {"predict": lambda self, features: None})()

    result = service.assess(
        _sender_profile(history_count=10, avg_amount=100, known_receivers=["known@upi"]),
        _receiver_risk(),
        _intelligence(),
        _transaction(amount=600),
    )

    assert "Amount is unusually high for this sender" in result["reasons"]
    assert "New beneficiary detected" in result["reasons"]
    assert result["risk_score"] == 30
    assert result["risk_level"] == "MEDIUM"


def test_unverified_report_cannot_turn_high_ml_score_into_high_risk():
    service = RiskAssessmentService()
    service.model_service = type(
        "HighConfidenceModel",
        (),
        {"predict": lambda self, features: {"model_loaded": True, "probability": 0.99}},
    )()
    intelligence = _intelligence()
    intelligence["unverified_reports"] = 1

    result = service.assess(
        _sender_profile(),
        _receiver_risk(),
        intelligence,
        _transaction(amount=100),
    )

    assert result["risk_score"] <= 59
    assert result["risk_level"] == "MEDIUM"
