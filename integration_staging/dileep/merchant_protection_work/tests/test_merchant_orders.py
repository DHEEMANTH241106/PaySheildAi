from .conftest import create_order, register


def test_registration_duplicate_profile_patch(client):
    profile, headers = register(client)
    duplicate = client.post("/api/v1/merchant/register", json={
        "user_id": "other-user",
        "merchant_name": "Another Owner",
        "shop_name": "Other Shop",
        "email": profile["email"],
        "phone_number": "+919876543211",
        "registered_upi_id": "other@demo.upi",
    })
    assert duplicate.status_code == 409
    fetched = client.get("/api/v1/merchant/profile", headers=headers)
    assert fetched.status_code == 200
    patched = client.patch("/api/v1/merchant/profile", headers=headers, json={"shop_name": "Updated Store"})
    assert patched.status_code == 200
    assert patched.json()["shop_name"] == "Updated Store"


def test_invalid_profile_fields_rejected(client):
    response = client.post("/api/v1/merchant/register", json={
        "user_id": "bad",
        "merchant_name": "Bad",
        "shop_name": "Shop",
        "email": "not-an-email",
        "phone_number": "no-phone",
        "registered_upi_id": "not-upi",
    })
    assert response.status_code == 422


def test_create_order_rejects_negative_amount_and_generates_qr(client):
    _, headers = register(client)
    invalid = client.post("/api/v1/merchant/orders", headers=headers, json={
        "product_name": "Bad", "amount_paise": -1,
    })
    assert invalid.status_code == 422
    order = create_order(client, headers)
    assert order["order_status"] == "PENDING"
    assert order["expected_amount_paise"] == 50000
    qr = client.get(f"/api/v1/merchant/orders/{order['order_id']}/qr", headers=headers)
    assert qr.status_code == 200
    assert qr.headers["content-type"] == "image/png"
    assert qr.content.startswith(b"\x89PNG")


def test_expiry_and_cancelled_order_cannot_be_cancelled_again(client):
    _, headers = register(client)
    order = create_order(client, headers)
    cancelled = client.patch(f"/api/v1/merchant/orders/{order['order_id']}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["order_status"] == "CANCELLED"
    assert client.patch(f"/api/v1/merchant/orders/{order['order_id']}/cancel", headers=headers).status_code == 409
    assert client.get(f"/api/v1/merchant/orders/{order['order_id']}/qr", headers=headers).status_code == 409


def test_other_merchant_cannot_read_or_export_order(client):
    _, headers_a = register(client, "Asha")
    _, headers_b = register(client, "Bela")
    order = create_order(client, headers_a)
    assert client.get(f"/api/v1/merchant/orders/{order['order_id']}", headers=headers_b).status_code == 404
    verify = client.post(
        f"/api/v1/merchant/orders/{order['order_id']}/verify",
        headers=headers_b,
        json={"transaction_reference": "not-owned"},
    )
    assert verify.status_code == 404
    assert client.get(f"/api/v1/merchant/orders", headers=headers_b).json()["total"] == 0
    assert client.get("/api/v1/merchant/transactions/export", headers=headers_b).text.count("\n") == 1
