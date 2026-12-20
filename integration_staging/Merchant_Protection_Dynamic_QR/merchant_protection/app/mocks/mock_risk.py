"""Deterministic, fictional risk scores for local demonstrations."""


def assess_demo_transaction(transaction_reference: str, sender_id: str = ""):
    if sender_id == "demo-high-risk":
        return {
            "transaction_id": transaction_reference,
            "risk_level": "HIGH",
            "risk_score": 85,
            "reasons": ["Deterministic high-risk demonstration scenario"],
            "recommended_action": "REVIEW",
            "source": "MOCK_RISK_ADAPTER",
        }
    return {
        "transaction_id": transaction_reference,
        "risk_level": "LOW",
        "risk_score": 10,
        "reasons": ["No configured demonstration risk indicators"],
        "recommended_action": "ALLOW",
        "source": "MOCK_RISK_ADAPTER",
    }
