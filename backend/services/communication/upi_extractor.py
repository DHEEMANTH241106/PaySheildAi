import re
from typing import Dict, List, Optional

from backend.services.communication.config import logger

# Matches UPI IDs like reward123@upi while avoiding email domains like user@gmail.com
UPI_ID_REGEX = re.compile(r"\b[a-zA-Z0-9._-]+@[a-zA-Z0-9]+\b(?!\.[a-zA-Z0-9])")


class UPIExtractor:
    """
    Component C: UPI ID extraction and reputation lookup.
    Extraction alone does not prove that a UPI ID exists or is fraudulent.
    """

    def extract_upi_ids(self, message: str) -> List[str]:
        if not message:
            return []

        matches = UPI_ID_REGEX.findall(message)
        seen = set()
        extracted: List[str] = []
        for upi_id in matches:
            normalized_key = upi_id.lower()
            if normalized_key not in seen:
                seen.add(normalized_key)
                extracted.append(upi_id)
        return extracted

    def extract_and_lookup(self, message: str, intelligence_adapter: Optional[object] = None) -> Dict:
        upi_ids = self.extract_upi_ids(message)
        logger.info(f"Extracted {len(upi_ids)} unique UPI ID(s) from message.")

        reputations: List[Dict] = []
        for upi_id in upi_ids:
            if intelligence_adapter is not None:
                rep = intelligence_adapter.lookup_upi_reputation(upi_id)
            else:
                rep = {
                    "upi_id": upi_id,
                    "status": "UNKNOWN",
                    "validated_reports": 0,
                    "unverified_reports": 0,
                    "source": "NONE",
                }
            reputations.append(rep)

        return {
            "extracted_upi_ids": upi_ids,
            "upi_reputations": reputations,
        }
