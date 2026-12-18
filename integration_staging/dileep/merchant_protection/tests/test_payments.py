from concurrent.futures import ThreadPoolExecutor

from .conftest import create_order, register


def simulate(client, headers, order_id, scenario="SUCCESS", reference=None):
    response = client.post("/api/v1/demo/payments/simulate", headers=headers, json={
        "order_id": order_id,
        "scenario": scenario,
        "transaction_reference": reference,
    })
    assert response.status_code == 200, response.text
    return response.json()


def verify(client, headers, order_id, reference):
    return client.post(
        f"/api/v1/merchant/orders/{order_id}/verify",
        headers=headers,
        json={"transaction_reference": reference},
    )


def test_success_verification_is_paid_and_idempotent(client):
    _, headers = register(client)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"])
    result = verify(client, headers, order["order_id"], payment["transaction_reference"])
    assert result.status_code == 200
    assert result.json()["verification_status"] == "VERIFIED"
    assert result.json()["order_status"] == "PAID"
    repeated = verify(client, headers, order["order_id"], payment["transaction_reference"])
    assert repeated.json()["verification_id"] == result.json()["verification_id"]
    dashboard = client.get("/api/v1/merchant/dashboard", headers=headers).json()
    assert dashboard["verified_payments"] == 1
    assert dashboard["total_verified_amount_paise"] == 50000
    assert client.patch(
        f"/api/v1/merchant/orders/{order['order_id']}/cancel", headers=headers
    ).status_code == 409


def test_mismatch_pending_failed_and_missing_results(client):
    _, headers = register(client)
    for scenario, expected in [
        ("INCORRECT_AMOUNT", "AMOUNT_MISMATCH"),
        ("INCORRECT_RECEIVER", "RECEIVER_MISMATCH"),
        ("PENDING", "PENDING"),
        ("FAILED", "PAYMENT_FAILED"),
    ]:
        order = create_order(client, headers)
        payment = simulate(client, headers, order["order_id"], scenario)
        result = verify(client, headers, order["order_id"], payment["transaction_reference"])
        assert result.json()["verification_status"] == expected
        assert result.json()["order_status"] == "PENDING"
    order = create_order(client, headers)
    result = verify(client, headers, order["order_id"], "NO-SUCH-TRUSTED-RECORD")
    assert result.json()["verification_status"] == "NOT_FOUND"
    assert result.json()["order_status"] == "PENDING"


def test_previously_used_reference_is_rejected(client):
    _, headers = register(client)
    first = create_order(client, headers)
    record = simulate(client, headers, first["order_id"])
    assert verify(client, headers, first["order_id"], record["transaction_reference"]).json()["verification_status"] == "VERIFIED"
    second = create_order(client, headers)
    duplicate = simulate(client, headers, second["order_id"], "PREVIOUSLY_USED", record["transaction_reference"])
    result = verify(client, headers, second["order_id"], duplicate["transaction_reference"])
    assert result.json()["verification_status"] == "DUPLICATE_REFERENCE"
    assert result.json()["order_status"] == "PENDING"


def test_reference_attached_to_a_different_unverified_order_is_mismatch(client):
    _, headers = register(client)
    original = create_order(client, headers)
    payment = simulate(client, headers, original["order_id"])
    other_order = create_order(client, headers)
    result = verify(client, headers, other_order["order_id"], payment["transaction_reference"])
    assert result.json()["verification_status"] == "ORDER_MISMATCH"
    assert result.json()["order_status"] == "PENDING"


def test_missing_record_simulation_and_untrusted_claim_cannot_pay_order(client):
    _, headers = register(client)
    order = create_order(client, headers)
    missing = simulate(client, headers, order["order_id"], "MISSING")
    assert missing["created"] is False
    result = verify(client, headers, order["order_id"], "CUSTOMER-CLAIM-ONLY")
    assert result.json()["verification_status"] == "NOT_FOUND"
    assert result.json()["order_status"] == "PENDING"


def test_high_risk_is_separate_from_verified_payment(client):
    _, headers = register(client)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"], "HIGH_RISK")
    result = verify(client, headers, order["order_id"], payment["transaction_reference"])
    assert result.json()["verification_status"] == "VERIFIED"
    assert result.json()["risk_level"] == "HIGH"
    assert result.json()["risk_reasons"]
    assert result.json()["order_status"] == "PAID"
    alerts = client.get("/api/v1/merchant/alerts", headers=headers).json()["items"]
    assert any(alert["alert_type"] == "SUSPICIOUS_TRANSACTION" for alert in alerts)


def test_verification_repeats_are_safe_across_concurrent_requests(client):
    _, headers = register(client)
    order = create_order(client, headers)
    payment = simulate(client, headers, order["order_id"])

    def request():
        return verify(client, headers, order["order_id"], payment["transaction_reference"])

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: request(), range(4)))
    assert all(result.status_code == 200 for result in results)
    assert len({result.json()["verification_id"] for result in results}) == 1
    assert client.get("/api/v1/merchant/dashboard", headers=headers).json()["verified_payments"] == 1
