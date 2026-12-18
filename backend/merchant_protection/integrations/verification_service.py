"""Adapter for the trusted payment verification service.

The local adapter reads server-created simulated records; it never trusts a
browser-provided payment status. Set VERIFICATION_SERVICE_URL to use a service.
"""
import httpx

from merchant_protection.config import HTTP_TIMEOUT_SECONDS, VERIFICATION_SERVICE_URL
from merchant_protection.mocks.mock_verification import get_simulated_payment


def get_trusted_payment(db, order_id: str, transaction_reference: str):
    if VERIFICATION_SERVICE_URL:
        try:
            response = httpx.post(
                f"{VERIFICATION_SERVICE_URL}/verify",
                json={"order_id": order_id, "transaction_reference": transaction_reference},
                timeout=HTTP_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return {"unavailable": True}

    return get_simulated_payment(db, transaction_reference)
