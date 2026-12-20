"""Create a non-payment demo QR payload; it cannot initiate a real UPI payment."""
from io import BytesIO

import qrcode
from qrcode.image.pil import PilImage


def create_order_qr(order):
    payload = (
        "PAYSHIELD-DEMO|NO-REAL-MONEY|"
        f"order={order.order_id}|merchant={order.merchant_id}|"
        f"receiver={order.receiver_upi_id}|amount_paise={order.expected_amount_paise}|"
        f"currency={order.currency}|reference={order.payment_reference}"
    )
    image = qrcode.make(payload, image_factory=PilImage)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
