"""
hunter_client.py
────────────────
Email lookup via Hunter.io API.
Docs: https://hunter.io/api-documentation/v2
"""

import os
import logging
import httpx
from typing import Optional
from dataclasses import dataclass

log = logging.getLogger(__name__)
HUNTER_BASE_URL = "https://api.hunter.io/v2"


@dataclass
class EmailResult:
    email: Optional[str]
    confidence: int
    first_name: str
    last_name: str
    domain: str
    sources: list[str]
    status: str


class HunterClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("HUNTER_API_KEY")
        if not self.api_key:
            raise ValueError("HUNTER_API_KEY not set.")

    def _domain_from_company(self, company: str) -> str:
        slug = (
            company.lower()
            .replace(" ", "")
            .replace(",", "")
            .replace(".", "")
            .replace("inc", "")
            .replace("llc", "")
            .strip()
        )
        return f"{slug}.com"

    def find_email(self, first_name: str, last_name: str, company: str) -> EmailResult:
        domain = self._domain_from_company(company)
        params = {
            "first_name": first_name,
            "last_name": last_name,
            "domain": domain,
            "api_key": self.api_key,
        }
        try:
            with httpx.Client(timeout=10) as client:
                response = client.get(f"{HUNTER_BASE_URL}/email-finder", params=params)
                response.raise_for_status()
                data = response.json().get("data", {})
        except httpx.HTTPStatusError as e:
            log.warning(f"Hunter HTTP error for {first_name} {last_name}: {e}")
            return self._empty_result(first_name, last_name, domain)
        except Exception as e:
            log.error(f"Hunter unexpected error: {e}")
            return self._empty_result(first_name, last_name, domain)

        log.info(f"  Hunter → {data.get('email', 'not found')} ({data.get('score', 0)}%)")
        return EmailResult(
            email=data.get("email"),
            confidence=data.get("score", 0),
            first_name=first_name,
            last_name=last_name,
            domain=domain,
            sources=[s.get("uri", "") for s in data.get("sources", [])],
            status=data.get("verification", {}).get("status", "unknown"),
        )

    @staticmethod
    def _empty_result(first_name: str, last_name: str, domain: str) -> "EmailResult":
        return EmailResult(
            email=None, confidence=0,
            first_name=first_name, last_name=last_name,
            domain=domain, sources=[], status="unknown",
        )


def mock_find_email(first_name: str, last_name: str, company: str) -> EmailResult:
    """Fake email result for demo mode — no API call."""
    import random
    domain = f"{company.lower().replace(' ', '')}.com"
    patterns = [
        f"{first_name.lower()}.{last_name.lower()}@{domain}",
        f"{first_name[0].lower()}{last_name.lower()}@{domain}",
        f"{first_name.lower()}@{domain}",
    ]
    return EmailResult(
        email=random.choice(patterns),
        confidence=random.randint(55, 95),
        first_name=first_name, last_name=last_name,
        domain=domain, sources=[f"https://blog.{domain}/team"], status="valid",
    )
