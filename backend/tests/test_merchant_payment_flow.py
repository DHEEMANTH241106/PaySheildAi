from database.tables import CommunicationFlag


def test_merchant_auth_report_and_simulated_payment_persist(api_context):
    client, session_factory = api_context

    unauthorized = client.get(
        "/api/v1/merchant/profile",
        headers={"X-Merchant-ID": "invalid-merchant"},
    )
    assert unauthorized.status_code == 401

    registration = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "runtime-test-merchant",
            "merchant_name": "Runtime Test Merchant",
            "shop_name": "Runtime Test Store",
            "email": "runtime-test@example.test",
            "phone_number": "+919876543210",
            "registered_upi_id": "runtimetest@upi",
        },
    )
    assert registration.status_code == 201, registration.text
    headers = {"X-Merchant-ID": registration.json()["merchant_id"]}

    report = client.post(
        "/api/v1/merchant/report-fraud",
        headers=headers,
        json={
            "description": "Suspicious payment activity reported for integration testing.",
            "suspicious_upi_id": "merchantreport723@upi",
        },
    )
    assert report.status_code == 201, report.text

    order = client.post(
        "/api/v1/merchant/orders",
        headers=headers,
        json={"product_name": "Test item", "amount_paise": 25000},
    )
    assert order.status_code == 201, order.text
    order_id = order.json()["order_id"]

    payment = client.post(
        "/api/v1/demo/payments/simulate",
        headers=headers,
        json={"order_id": order_id, "scenario": "SUCCESS"},
    )
    assert payment.status_code == 200, payment.text

    verification = client.post(
        f"/api/v1/merchant/orders/{order_id}/verify",
        headers=headers,
        json={"transaction_reference": payment.json()["transaction_reference"]},
    )
    assert verification.status_code == 200, verification.text
    assert verification.json()["verification_status"] == "VERIFIED"
    assert verification.json()["order_status"] == "PAID"

    status = client.get(
        f"/api/v1/merchant/orders/{order_id}/payment-status",
        headers=headers,
    )
    assert status.status_code == 200
    assert status.json()["verification_status"] == "VERIFIED"

    db = session_factory()
    try:
        flag = db.query(CommunicationFlag).filter_by(
            suspicious_upi_id="merchantreport723@upi"
        ).one()
        assert flag.evidence_status == "REPORTED"
    finally:
        db.close()


def test_payment_mismatches_and_high_risk_signal_keep_payment_state_correct(api_context):
    client, _ = api_context
    registration = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "scenario-test-merchant",
            "merchant_name": "Scenario Test Merchant",
            "shop_name": "Scenario Test Store",
            "email": "scenario-test@example.test",
            "phone_number": "+919876543211",
            "registered_upi_id": "scenariotest@upi",
        },
    )
    assert registration.status_code == 201, registration.text
    headers = {"X-Merchant-ID": registration.json()["merchant_id"]}

    scenarios = [
        ("INCORRECT_AMOUNT", "AMOUNT_MISMATCH"),
        ("INCORRECT_RECEIVER", "RECEIVER_MISMATCH"),
        ("PENDING", "PENDING"),
        ("FAILED", "PAYMENT_FAILED"),
    ]
    for index, (scenario, expected_status) in enumerate(scenarios):
        order = client.post(
            "/api/v1/merchant/orders",
            headers=headers,
            json={"product_name": f"Test item {index}", "amount_paise": 25000},
        )
        assert order.status_code == 201, order.text
        order_id = order.json()["order_id"]

        payment = client.post(
            "/api/v1/demo/payments/simulate",
            headers=headers,
            json={"order_id": order_id, "scenario": scenario},
        )
        assert payment.status_code == 200, payment.text

        verification = client.post(
            f"/api/v1/merchant/orders/{order_id}/verify",
            headers=headers,
            json={"transaction_reference": payment.json()["transaction_reference"]},
        )
        assert verification.status_code == 200, verification.text
        assert verification.json()["verification_status"] == expected_status
        assert verification.json()["order_status"] == "PENDING"

    high_risk_order = client.post(
        "/api/v1/merchant/orders",
        headers=headers,
        json={"product_name": "High risk demo item", "amount_paise": 25000},
    )
    assert high_risk_order.status_code == 201, high_risk_order.text
    order_id = high_risk_order.json()["order_id"]

    high_risk_payment = client.post(
        "/api/v1/demo/payments/simulate",
        headers=headers,
        json={"order_id": order_id, "scenario": "HIGH_RISK"},
    )
    assert high_risk_payment.status_code == 200, high_risk_payment.text
    verification = client.post(
        f"/api/v1/merchant/orders/{order_id}/verify",
        headers=headers,
        json={"transaction_reference": high_risk_payment.json()["transaction_reference"]},
    )
    assert verification.status_code == 200, verification.text
    assert verification.json()["verification_status"] == "VERIFIED"
    assert verification.json()["order_status"] == "PAID"
    assert verification.json()["risk_level"] == "HIGH"
