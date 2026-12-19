from io import BytesIO
from datetime import datetime

from PIL import Image

from database.tables import CommunicationFlag
from merchant_protection.models import PaymentRecord
from merchant_protection.services import guna_screenshot_verification_service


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


def test_screenshot_verification_compares_extracted_fields_and_rejects_bad_uploads(
    api_context, monkeypatch
):
    client, session_factory = api_context
    registration = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "screenshot-test-merchant",
            "merchant_name": "Screenshot Test Merchant",
            "shop_name": "Screenshot Test Store",
            "email": "screenshot-test@example.test",
            "phone_number": "+919876543212",
            "registered_upi_id": "screenshottest@upi",
        },
    )
    assert registration.status_code == 201, registration.text
    merchant_id = registration.json()["merchant_id"]
    headers = {"X-Merchant-ID": merchant_id}
    order_response = client.post(
        "/api/v1/merchant/orders",
        headers=headers,
        json={"product_name": "Screenshot test item", "amount_paise": 25000},
    )
    assert order_response.status_code == 201, order_response.text
    order_id = order_response.json()["order_id"]
    payment = client.post(
        "/api/v1/demo/payments/simulate",
        headers=headers,
        json={
            "order_id": order_id,
            "scenario": "SUCCESS",
            "transaction_reference": "PAYMENTREFABC123456",
        },
    )
    assert payment.status_code == 200, payment.text

    db = session_factory()
    try:
        trusted_record = db.query(PaymentRecord).filter_by(
            order_id=order_id,
            transaction_reference="PAYMENTREFABC123456",
        ).one()
        trusted_fields = {
            "amount": trusted_record.amount_paise / 100,
            "receiver_upi_id": trusted_record.receiver_upi_id,
            "timestamp": trusted_record.payment_timestamp.isoformat(),
            "payment_status": trusted_record.payment_status,
        }
    finally:
        db.close()

    def extract_fields(_image_path, fields=trusted_fields, reference="PAYMENTREFABC123456"):
        return {
            "success": True,
            "raw_text": f"Transaction ID: {reference}",
            "extracted_fields": fields,
            "missing_fields": [],
            "warnings": [],
        }

    monkeypatch.setattr(
        guna_screenshot_verification_service,
        "extract_payment_data",
        extract_fields,
    )
    monkeypatch.setattr(
        guna_screenshot_verification_service,
        "analyze_image_security",
        lambda _path: {
            "risk_score": 0,
            "risk_level": "LOW",
            "flagged_for_review": False,
            "indicators": [],
            "disclaimer": "Heuristic image checks cannot confirm payment settlement.",
        },
    )
    image = Image.new("RGB", (640, 480), "white")
    image_bytes = BytesIO()
    image.save(image_bytes, format="PNG")

    def upload(
        fields=trusted_fields,
        reference="PAYMENTREFABC123456",
        filename="test.png",
        contents=None,
        ocr_success=True,
    ):
        monkeypatch.setattr(
            guna_screenshot_verification_service,
            "extract_payment_data",
            lambda _path: {
                "success": ocr_success,
                "error": None if ocr_success else "OCR engine unavailable",
                "raw_text": f"Transaction ID: {reference}",
                "extracted_fields": fields,
                "missing_fields": [] if ocr_success else ["amount", "receiver_upi_id"],
                "warnings": [] if ocr_success else ["OCR engine unavailable"],
            },
        )
        return client.post(
            f"/api/v1/merchant/orders/{order_id}/verify-screenshot",
            headers=headers,
            files={
                "file": (
                    filename,
                    contents if contents is not None else image_bytes.getvalue(),
                    "image/png",
                )
            },
        )

    matched = upload()
    assert matched.status_code == 200, matched.text
    assert matched.json()["verification_status"] == "MATCHED_TO_RECORD"
    assert matched.json()["extracted_fields"]["amount"] == 250
    assert matched.json()["extracted_fields"]["receiver_upi_id"] == "screenshottest@upi"
    assert matched.json()["recommended_action"] == "MATCHED_TO_DEMO_RECORD_NOT_BANK_SETTLEMENT"
    assert matched.json()["payment_confirmation_status"] == "UNAVAILABLE"

    amount_fields = {**trusted_fields, "amount": 125}
    amount_mismatch = upload(fields=amount_fields)
    assert amount_mismatch.json()["verification_status"] == "MISMATCH"
    assert "amount" in amount_mismatch.json()["mismatched_fields"]

    receiver_fields = {**trusted_fields, "receiver_upi_id": "attacker@upi"}
    receiver_mismatch = upload(fields=receiver_fields)
    assert receiver_mismatch.json()["verification_status"] == "MISMATCH"
    assert "receiver_upi_id" in receiver_mismatch.json()["mismatched_fields"]

    unknown_reference = upload(reference="UNKNOWNREFERENCE123")
    assert unknown_reference.json()["verification_status"] == "NOT_FOUND"

    unsupported = upload(filename="test.gif")
    assert unsupported.status_code == 400
    invalid_image = upload(filename="broken.png", contents=b"not an image")
    assert invalid_image.status_code == 400

    unavailable_ocr = upload(ocr_success=False)
    assert unavailable_ocr.status_code == 200, unavailable_ocr.text
    assert unavailable_ocr.json()["verification_status"] == "INCOMPLETE"
    assert unavailable_ocr.json()["ocr_error"] == "OCR engine unavailable"
    assert unavailable_ocr.json()["image_security"]["risk_score"] == 0
    assert unavailable_ocr.json()["recommended_action"] == "UPLOAD_A_CLEARER_SCREENSHOT"
    assert unavailable_ocr.json()["payment_confirmation_status"] == "UNAVAILABLE"

    short_created = client.post(
        "/api/v1/merchant/qr-sessions",
        headers=headers,
        json={
            "merchant_upi_id": "screenshottest@upi",
            "validity_seconds": 30,
            "validity_minutes": 1,
            "currency": "INR",
        },
    )
    assert short_created.status_code == 201, short_created.text
    short_session = short_created.json()
    expires = datetime.fromisoformat(short_session["expires_at"].replace("Z", "+00:00"))
    created_at = datetime.fromisoformat(short_session["created_at"].replace("Z", "+00:00"))
    assert 29 <= (expires - created_at).total_seconds() <= 31


def test_qr_session_expiration_and_demo_success(api_context):
    client, _ = api_context
    registration = client.post(
        "/api/v1/merchant/register",
        json={
            "user_id": "qr-session-test",
            "merchant_name": "QR Session Test",
            "shop_name": "QR Test Store",
            "email": "qr-session@example.test",
            "phone_number": "+919876543213",
            "registered_upi_id": "qr-session-test@upi",
        },
    )
    assert registration.status_code == 201, registration.text
    merchant_id = registration.json()["merchant_id"]
    headers = {"X-Merchant-ID": merchant_id}

    created = client.post(
        "/api/v1/merchant/qr-sessions",
        headers=headers,
        json={
            "merchant_upi_id": "qr-session-test@upi",
            "merchant_name": "QR Test Store",
            "amount_paise": 25000,
            "validity_minutes": 1,
            "currency": "INR",
        },
    )
    assert created.status_code == 201, created.text
    session = created.json()
    assert session["payment_status"] == "PENDING"
    assert session["upi_uri"].startswith("upi://pay?")

    confirmed = client.post(
        f"/api/v1/merchant/qr-sessions/{session['session_id']}/demo-confirm",
        headers=headers,
        params={"scenario": "SUCCESS"},
    )
    assert confirmed.status_code == 200, confirmed.text
    confirmed_session = confirmed.json()
    assert confirmed_session["payment_status"] == "SUCCESS"
    assert confirmed_session["received_amount_paise"] == 25000
    assert confirmed_session["transaction_id"]

    duplicate_confirm = client.post(
        f"/api/v1/merchant/qr-sessions/{session['session_id']}/demo-confirm",
        headers=headers,
        params={"scenario": "SUCCESS"},
    )
    assert duplicate_confirm.status_code == 200
    assert duplicate_confirm.json()["transaction_id"] == confirmed_session["transaction_id"]
