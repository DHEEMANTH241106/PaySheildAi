from scripts.generate_synthetic_transaction_dataset import generate_records
from services.transaction.feature_engineering import FeatureEngineeringService
from database.tables import CommunicationFlag


def test_synthetic_transaction_data_is_labelled_and_deterministic():
    first = generate_records(row_count=600, seed=7)
    second = generate_records(row_count=600, seed=7)

    assert first.equals(second)
    assert set(first["data_source"]) == {"SYNTHETIC_DEMO_ONLY"}
    assert {"SYNTHETIC_GENUINE", "SYNTHETIC_FRAUD"} == set(first["receiver_label"])
    assert set(first["fraud_label"]) == {0, 1}
    assert first["sender_upi_id"].is_unique
    assert first["receiver_upi_id"].is_unique


def test_unverified_intelligence_is_not_counted_as_confirmed_receiver_reports():
    features = FeatureEngineeringService().extract_features(
        {
            "amount": 500,
            "receiver_upi_id": "receiver-demo@upi",
        },
        {
            "avg_amount": 500,
            "recent_velocity": 1,
            "known_receivers": [],
        },
        {
            "fraud_report_count": 1,
            "validated_reports": 0,
            "unverified_reports": 1,
        },
        {
            "validated_reports": 0,
            "unverified_reports": 1,
            "signals": [{"evidence_status": "UNVERIFIED"}],
        },
    )

    assert features["receiver_report_count"] == 0
    assert features["validated_reports"] == 0
    assert features["unverified_reports"] == 1
    assert features["communication_flag"] == 1


def test_transaction_api_accepts_upi_sender_and_location_context(api_context, monkeypatch):
    client, _ = api_context
    from api.transaction import assessment_service

    monkeypatch.setattr(assessment_service.model_service, "predict", lambda _features: None)
    response = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-UPI-SENDER-TEST",
            "sender_id": "sender-demo@upi",
            "receiver_upi_id": "shop-demo@upi",
            "amount": 350,
            "currency": "INR",
            "transaction_type": "P2M",
            "timestamp": "2026-12-19T10:00:00+05:30",
            "location_metadata": "Hyderabad · sample only",
        },
    )

    assert response.status_code == 200, response.text
    details = response.json()["details"]
    assert details["history_availability"] == "NO_HISTORY"
    assert details["fraud_prediction"] is None
    assert details["intelligence_indicators"] == []


def test_saved_transaction_model_is_loaded_by_the_assessment_api(api_context):
    client, _ = api_context
    response = client.post(
        "/api/v1/transactions/assess",
        json={
            "transaction_id": "TXN-TRAINED-MODEL-TEST",
            "sender_id": "normal-sender@upi",
            "receiver_upi_id": "normal-shop@upi",
            "amount": 350,
            "currency": "INR",
            "transaction_type": "P2M",
            "timestamp": "2026-12-19T10:00:00+05:30",
        },
    )

    assert response.status_code == 200, response.text
    details = response.json()["details"]
    assert details["assessment_method"] == "HYBRID"
    assert details["model_name"] in {
        "logistic_regression",
        "decision_tree",
        "random_forest",
        "gradient_boosting",
        "xgboost",
        "extra_trees",
        "ada_boost",
        "hist_gradient_boosting",
        "knn",
        "gaussian_nb",
        "rbf_svm",
    }
    assert details["fraud_prediction"] in (True, False)
    assert 0 <= details["fraud_probability"] <= 1


def test_model_api_scenarios_keep_unverified_signals_below_confirmed_fraud(api_context):
    client, session_factory = api_context

    def assess(transaction_id, receiver, amount):
        response = client.post(
            "/api/v1/transactions/assess",
            json={
                "transaction_id": transaction_id,
                "sender_id": "scenario-sender@upi",
                "receiver_upi_id": receiver,
                "amount": amount,
                "currency": "INR",
                "transaction_type": "P2P",
                "timestamp": "2026-12-19T10:00:00+05:30",
            },
        )
        assert response.status_code == 200, response.text
        return response.json()

    normal = assess("TXN-MODEL-NORMAL", "normal-scenario@upi", 350)
    assert normal["risk_level"] != "HIGH"
    assert normal["details"]["fraud_probability"] is not None

    high_value = assess("TXN-MODEL-HIGH-VALUE", "highvalue-scenario@upi", 25000)
    assert high_value["details"]["fraud_probability"] is not None

    communication = client.post(
        "/api/communication/analyze",
        json={
            "message": (
                "Pay 100 processing fee to scenario-unverified@upi immediately "
                "to claim your reward."
            )
        },
    )
    assert communication.status_code == 200, communication.text
    unverified = assess(
        "TXN-MODEL-UNVERIFIED",
        "scenario-unverified@upi",
        350,
    )
    assert unverified["risk_score"] < 60
    assert any(
        signal["evidence_status"] == "UNVERIFIED"
        for signal in unverified["details"]["intelligence_indicators"]
    )

    db = session_factory()
    try:
        flag = db.query(CommunicationFlag).filter_by(
            suspicious_upi_id="scenario-unverified@upi"
        ).one()
        flag.evidence_status = "VALIDATED"
        db.commit()
    finally:
        db.close()

    confirmed = assess(
        "TXN-MODEL-CONFIRMED",
        "scenario-unverified@upi",
        350,
    )
    assert confirmed["risk_level"] == "HIGH"
    assert confirmed["risk_score"] >= 60
    assert any(
        signal["evidence_status"] == "VALIDATED"
        for signal in confirmed["details"]["intelligence_indicators"]
    )
