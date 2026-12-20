"""Risk-service adapter. Local risk scenarios are deterministic."""
import httpx

from app.config import HTTP_TIMEOUT_SECONDS, RISK_SERVICE_URL
from app.mocks.mock_risk import assess_demo_transaction


def assess_transaction(transaction_reference: str, sender_id: str = ""):
    if RISK_SERVICE_URL:
        try:
            response = httpx.post(
                f"{RISK_SERVICE_URL}/assess",
                json={"transaction_id": transaction_reference},
                timeout=HTTP_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError):
            return None
    return assess_demo_transaction(transaction_reference, sender_id)
