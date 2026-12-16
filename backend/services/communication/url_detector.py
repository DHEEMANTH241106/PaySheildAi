import re
from typing import Dict, List
from urllib.parse import urlparse

from backend.services.communication.config import logger

URL_REGEX = re.compile(r"https?://[^\s]+|www\.[^\s]+", re.IGNORECASE)
IPV4_REGEX = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")

URL_SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "rb.gy",
    "cutt.ly",
    "shorturl.at",
    "tiny.cc",
    "lnkd.in",
}

SUSPICIOUS_TLDS = {
    "xyz",
    "top",
    "club",
    "tk",
    "ml",
    "ga",
    "cf",
    "gq",
    "buzz",
    "click",
    "work",
}

PROTECTED_BRAND_DOMAINS = {
    "sbi": {"onlinesbi.sbi", "sbi.co.in", "bank.sbi"},
    "hdfc": {"hdfcbank.com", "hdfc.com"},
    "icici": {"icicibank.com"},
    "axis": {"axisbank.com"},
    "kotak": {"kotak.com"},
    "pnb": {"pnbindia.in"},
    "rbi": {"rbi.org.in"},
    "npci": {"npci.org.in"},
    "paytm": {"paytm.com"},
    "phonepe": {"phonepe.com"},
    "gpay": {"pay.google.com"},
    "bhim": {"bhimupi.org.in"},
    "amazon": {"amazon.in", "amazon.com"},
    "flipkart": {"flipkart.com"},
}

LOOKALIKE_BRAND_TOKENS = {
    "paytmm",
    "paytm-verify",
    "sb1",
    "onlinesb1",
    "hdfc-kyc",
    "icici-kyc",
    "gpay-reward",
    "phonepe-claim",
    "fake-bank",
    "fake-cashback",
}

SUSPICIOUS_URL_KEYWORDS = {
    "kyc",
    "verify",
    "claim",
    "reward",
    "cashback",
    "lottery",
    "prize",
    "refund",
    "urgent",
    "suspended",
    "blocked",
    "unlock",
    "fake",
}


class URLDetector:
    """
    Component B: Passive URL extraction and heuristic characteristic analysis.
    Does not open, fetch, or visit any extracted URLs.
    """

    def extract_urls(self, message: str) -> List[str]:
        if not message:
            return []

        raw_matches = URL_REGEX.findall(message)
        seen = set()
        extracted: List[str] = []
        for match in raw_matches:
            cleaned = match.rstrip(".,;:!?)]}\"'")
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                extracted.append(cleaned)
        return extracted

    def analyze_url(self, url: str) -> Dict:
        """Inspect URL characteristics passively without making network requests."""
        findings: List[str] = []
        parse_target = url if url.lower().startswith(("http://", "https://")) else f"http://{url}"

        try:
            parsed = urlparse(parse_target)
            hostname = (parsed.hostname or "").lower()
            path_and_query = f"{parsed.path} {parsed.query}".lower()
        except ValueError:
            return {
                "url": url,
                "hostname": "",
                "is_suspicious": True,
                "characteristics": ["MALFORMED_URL"],
                "reasons": ["URL is malformed or unparseable"],
            }

        if not hostname or "." not in hostname and not IPV4_REGEX.match(hostname):
            findings.append("MALFORMED_URL")

        # 1. IP-address-based URL
        if IPV4_REGEX.match(hostname):
            findings.append("IP_ADDRESS_URL")

        # 2. URL shortener
        if hostname in URL_SHORTENERS or any(hostname.endswith(f".{s}") for s in URL_SHORTENERS):
            findings.append("URL_SHORTENER")

        # 3. Punycode / excessive hyphens or subdomains
        if "xn--" in hostname or hostname.count("-") >= 3 or hostname.count(".") >= 4:
            findings.append("SUSPICIOUS_DOMAIN_SPELLING")

        # 4. Suspicious TLD
        if "." in hostname:
            tld = hostname.rsplit(".", 1)[-1]
            if tld in SUSPICIOUS_TLDS:
                findings.append("SUSPICIOUS_TLD")

        # 5. Brand impersonation / misleading subdomain
        for brand, official_domains in PROTECTED_BRAND_DOMAINS.items():
            is_official = any(
                hostname == dom or hostname.endswith(f".{dom}") for dom in official_domains
            )
            if not is_official and brand in hostname:
                if any(hostname.startswith(f"{brand}.") or f".{brand}." in hostname for _ in [0]):
                    findings.append("MISLEADING_SUBDOMAIN")
                else:
                    findings.append("BRAND_IMPERSONATION")
                break

        if any(token in hostname for token in LOOKALIKE_BRAND_TOKENS):
            if "BRAND_IMPERSONATION" not in findings and "SUSPICIOUS_DOMAIN_SPELLING" not in findings:
                findings.append("SUSPICIOUS_DOMAIN_SPELLING")

        # 6. Suspicious keywords in domain or path
        combined_text = f"{hostname} {path_and_query}"
        matched_keywords = [kw for kw in SUSPICIOUS_URL_KEYWORDS if kw in combined_text]
        if matched_keywords:
            findings.append("SUSPICIOUS_URL_KEYWORDS")

        # Deduplicate characteristics while preserving order
        characteristics = list(dict.fromkeys(findings))
        reasons = self._build_reasons(characteristics)

        return {
            "url": url,
            "hostname": hostname,
            "is_suspicious": len(characteristics) > 0,
            "characteristics": characteristics,
            "reasons": reasons,
        }

    def analyze_message_urls(self, message: str) -> Dict:
        urls = self.extract_urls(message)
        logger.info(f"Extracted {len(urls)} unique URL(s) from message.")
        analyses = [self.analyze_url(url) for url in urls]
        suspicious_urls = [item["url"] for item in analyses if item["is_suspicious"]]
        return {
            "extracted_urls": urls,
            "url_analyses": analyses,
            "suspicious_urls": suspicious_urls,
            "has_suspicious_url": len(suspicious_urls) > 0,
        }

    @staticmethod
    def _build_reasons(characteristics: List[str]) -> List[str]:
        reason_map = {
            "MALFORMED_URL": "URL has malformed or invalid structure",
            "IP_ADDRESS_URL": "URL uses a raw IP address instead of a domain name",
            "URL_SHORTENER": "URL uses a link shortener that hides the destination",
            "SUSPICIOUS_DOMAIN_SPELLING": "URL has suspicious domain spelling or structure",
            "SUSPICIOUS_TLD": "URL uses a high-risk top-level domain",
            "MISLEADING_SUBDOMAIN": "URL uses a misleading brand-like subdomain",
            "BRAND_IMPERSONATION": "URL appears to impersonate a known bank or payment brand",
            "SUSPICIOUS_URL_KEYWORDS": "URL contains suspicious verification or reward keywords",
        }
        return [reason_map[c] for c in characteristics if c in reason_map]
