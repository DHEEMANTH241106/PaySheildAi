"""Generate demo QR codes or UPI payment-intent QR codes."""
from io import BytesIO
from urllib.parse import urlencode
import re

import qrcode

from merchant_protection.config import UPI_QR_MODE


def create_order_qr(order):
    if UPI_QR_MODE == "live":
        upi_id = (order.receiver_upi_id or "").strip()

        if not re.fullmatch(r"[A-Za-z0-9._-]+@[A-Za-z0-9.-]+", upi_id):
            raise ValueError("A valid merchant UPI ID is required for live QR generation.")

        if upi_id.lower().startswith(("demo", "test", "sample")):
            raise ValueError("Placeholder UPI IDs cannot be used for live QR generation.")

        merchant_name = order.merchant.merchant_name

        payload = "upi://pay?" + urlencode({
            "pa": upi_id,
            "pn": merchant_name,
            "am": f"{order.expected_amount_paise / 100:.2f}",
            "cu": "INR",
            "tr": order.payment_reference,
            "tn": f"PayShield Order {order.order_id}",
        })
    else:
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
