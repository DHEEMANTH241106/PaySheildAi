from backend.services.communication.analysis_engine import CommunicationAnalysisEngine
from backend.services.communication.intelligence_adapter import (
    BaseCommunicationIntelligenceAdapter,
    CommunicationIntelligenceAdapter,
    MockCommunicationIntelligenceAdapter,
    SharedDBCommunicationIntelligenceAdapter,
)
from backend.services.communication.message_classifier import MessageClassifier
from backend.services.communication.upi_extractor import UPIExtractor
from backend.services.communication.url_detector import URLDetector


def test_url_detector_extracts_multiple_and_deduplicates():
    detector = URLDetector()
    msg = (
        "Check https://fake-bank-example.com and also www.bit.ly/abc, "
        "or revisit https://fake-bank-example.com."
    )
    urls = detector.extract_urls(msg)
    assert urls == ["https://fake-bank-example.com", "www.bit.ly/abc"]


def test_url_detector_flags_suspicious_characteristics():
    detector = URLDetector()

    ip_res = detector.analyze_url("http://192.168.1.10/kyc")
    assert ip_res["is_suspicious"] is True
    assert "IP_ADDRESS_URL" in ip_res["characteristics"]

    shortener_res = detector.analyze_url("https://bit.ly/3xClaimNow")
    assert shortener_res["is_suspicious"] is True
    assert "URL_SHORTENER" in shortener_res["characteristics"]

    brand_res = detector.analyze_url("https://sbi-kyc-update.xyz/verify")
    assert brand_res["is_suspicious"] is True
    assert "BRAND_IMPERSONATION" in brand_res["characteristics"]
    assert "SUSPICIOUS_TLD" in brand_res["characteristics"]


def test_url_detector_does_not_flag_unfamiliar_benign_url():
    detector = URLDetector()
    res = detector.analyze_url("https://neighborhood-bakery.org/menu")
    assert res["is_suspicious"] is False
    assert res["characteristics"] == []


def test_url_detector_handles_malformed_url():
    detector = URLDetector()
    res = detector.analyze_url("http://[invalid-ipv6")
    assert res["is_suspicious"] is True
    assert "MALFORMED_URL" in res["characteristics"]


def test_upi_extractor_multiple_duplicates_and_email_exclusion():
    extractor = UPIExtractor()
    msg = (
        "Pay to reward123@upi or backup.pay@okaxis. "
        "Do not duplicate REWARD123@UPI. Contact support@gmail.com for help."
    )
    upis = extractor.extract_upi_ids(msg)
    assert upis == ["reward123@upi", "backup.pay@okaxis"]


def test_upi_reputation_statuses_and_unavailable_db():
    seed = {
        "flagged@upi": {"status": "CONFIRMED_FLAGGED", "validated_reports": 5, "unverified_reports": 1},
        "validated@ybl": {"status": "VALIDATED_REPORTS", "validated_reports": 2, "unverified_reports": 0},
        "unverified@ibl": {"status": "UNVERIFIED_REPORTS", "validated_reports": 0, "unverified_reports": 3},
    }
    adapter = CommunicationIntelligenceAdapter(available=True, seed_records=seed)
    extractor = UPIExtractor()

    res = extractor.extract_and_lookup(
        "Send to flagged@upi, validated@ybl, unverified@ibl, unknown@okicici",
        intelligence_adapter=adapter,
    )
    statuses = {item["upi_id"]: item["status"] for item in res["upi_reputations"]}
    assert statuses["flagged@upi"] == "CONFIRMED_FLAGGED"
    assert statuses["validated@ybl"] == "VALIDATED_REPORTS"
    assert statuses["unverified@ibl"] == "UNVERIFIED_REPORTS"
    assert statuses["unknown@okicici"] == "UNKNOWN"

    # Shared DB unavailable
    unavailable_adapter = CommunicationIntelligenceAdapter(available=False, seed_records=seed)
    res_unavail = extractor.extract_and_lookup("Send to flagged@upi", intelligence_adapter=unavailable_adapter)
    assert res_unavail["upi_reputations"][0]["status"] == "UNAVAILABLE"
    assert res_unavail["upi_reputations"][0]["source"] == "UNAVAILABLE"

    submit_status = unavailable_adapter.submit_indicators(
        upi_ids=["flagged@upi"], urls=[], risk_level="HIGH", risk_score=80
    )
    assert submit_status == "SHARED_DB_UNAVAILABLE"


def test_classifier_missing_artifact_fallback():
    classifier = MessageClassifier(
        model_path="nonexistent/model.pkl",
        vectorizer_path="nonexistent/vectorizer.pkl",
    )
    assert classifier.model_loaded is False
    pred = classifier.predict("Congratulations! You won ₹5,000 cashback.")
    assert pred["model_loaded"] is False
    assert pred["predicted_category"] == "UNKNOWN"


def test_engine_graceful_when_model_missing_and_db_unavailable():
    engine = CommunicationAnalysisEngine(
        classifier=MessageClassifier(
            model_path="nonexistent/model.pkl",
            vectorizer_path="nonexistent/vectorizer.pkl",
        ),
        intelligence_adapter=CommunicationIntelligenceAdapter(available=False),
    )
    result = engine.analyze_message(
        "Congratulations! You won ₹10,000 cashback. Pay ₹100 processing fee to reward123@upi."
    )
    assert result["message_status"] == "SUSPICIOUS"
    assert result["risk_level"] == "HIGH"
    assert result["fraud_intelligence_status"] == "SHARED_DB_UNAVAILABLE"


def test_shared_db_adapter_placeholder_respects_pending_schema():
    adapter = SharedDBCommunicationIntelligenceAdapter()
    assert isinstance(adapter, BaseCommunicationIntelligenceAdapter)
    assert isinstance(MockCommunicationIntelligenceAdapter(), BaseCommunicationIntelligenceAdapter)

    lookup = adapter.lookup_upi_reputation("reward123@upi")
    assert lookup["status"] == "UNKNOWN"
    assert lookup["source"] == "SHARED_DB_SCHEMA_PENDING"

    submit = adapter.submit_indicators(
        upi_ids=["reward123@upi"], urls=[], risk_level="HIGH", risk_score=85
    )
    assert submit == "SHARED_DB_SCHEMA_PENDING"
