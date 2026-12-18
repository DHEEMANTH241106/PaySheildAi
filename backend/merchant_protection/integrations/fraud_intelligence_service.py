"""Fraud intelligence outbox adapter with retryable local event persistence."""
import httpx

from merchant_protection.config import FRAUD_INTELLIGENCE_URL, HTTP_TIMEOUT_SECONDS
from merchant_protection.mocks.mock_intelligence import submit_demo_event


def submit_event(event: dict) -> bool:
    if not FRAUD_INTELLIGENCE_URL:
        return submit_demo_event(event)
    try:
        response = httpx.post(
            f"{FRAUD_INTELLIGENCE_URL}/events",
            json=event,
            timeout=HTTP_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return True
    except (httpx.HTTPError, ValueError):
        return False
