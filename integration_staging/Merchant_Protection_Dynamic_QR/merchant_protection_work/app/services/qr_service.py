"""Create a non-payment demo QR payload; it cannot initiate a real UPI payment."""
from io import BytesIO

import qrcode


def create_order_qr(order):
    payload = (
        "PAYSHIELD-DEMO|NO-REAL-MONEY|"
        f"order={order.order_id}|merchant={order.merchant_id}|"
        f"receiver={order.receiver_upi_id}|amount_paise={order.expected_amount_paise}|"
        f"currency={order.currency}|reference={order.payment_reference}"
    )
    image = qrcode.make(payload)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
