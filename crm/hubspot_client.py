"""
hubspot_client.py
─────────────────
HubSpot CRM v3 API — contact creation and update.
Docs: https://developers.hubspot.com/docs/api/crm/contacts
"""

import os
import logging
import httpx
from typing import Optional
from dataclasses import dataclass

log = logging.getLogger(__name__)
HUBSPOT_BASE = "https://api.hubapi.com"


@dataclass
class HubSpotContact:
    id: str
    email: str
    first_name: str
    last_name: str
    job_title: str
    company: str
    created: bool


class HubSpotClient:
    def __init__(self, access_token: Optional[str] = None):
        self.token = access_token or os.getenv("HUBSPOT_ACCESS_TOKEN")
        if not self.token:
            raise ValueError("HUBSPOT_ACCESS_TOKEN not set.")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def upsert_contact(
        self,
        email: str,
        first_name: str,
        last_name: str,
        job_title: str,
        company: str,
        linkedin_url: Optional[str] = None,
        source: str = "Automated Prospecting",
    ) -> HubSpotContact:
        properties = {
            "email": email, "firstname": first_name, "lastname": last_name,
            "jobtitle": job_title, "company": company,
        }
        if linkedin_url:
            properties["hs_linkedin_url"] = linkedin_url

        try:
            with httpx.Client(timeout=10) as client:
                r = client.post(
                    f"{HUBSPOT_BASE}/crm/v3/objects/contacts",
                    headers=self.headers, json={"properties": properties},
                )
                if r.status_code == 409:
                    return self._update_existing(email, properties)
                r.raise_for_status()
                data = r.json()
                log.info(f"  HubSpot → Created {first_name} {last_name} (id: {data['id']})")
                return HubSpotContact(
                    id=data["id"], email=email,
                    first_name=first_name, last_name=last_name,
                    job_title=job_title, company=company, created=True,
                )
        except httpx.HTTPStatusError as e:
            log.error(f"HubSpot error: {e.response.text}")
            raise

    def _update_existing(self, email: str, properties: dict) -> HubSpotContact:
        with httpx.Client(timeout=10) as client:
            r = client.patch(
                f"{HUBSPOT_BASE}/crm/v3/objects/contacts/{email}?idProperty=email",
                headers=self.headers, json={"properties": properties},
            )
            r.raise_for_status()
            data = r.json()
        log.info(f"  HubSpot → Updated existing (id: {data['id']})")
        return HubSpotContact(
            id=data["id"], email=email,
            first_name=properties.get("firstname", ""),
            last_name=properties.get("lastname", ""),
            job_title=properties.get("jobtitle", ""),
            company=properties.get("company", ""),
            created=False,
        )


def mock_upsert_contact(
    email: str, first_name: str, last_name: str, job_title: str, company: str, **kwargs
) -> HubSpotContact:
    """Fake HubSpot response for demo mode."""
    import random, string
    fake_id = "".join(random.choices(string.digits, k=10))
    log.info(f"  HubSpot [MOCK] → {first_name} {last_name} written (id: {fake_id})")
    return HubSpotContact(
        id=fake_id, email=email,
        first_name=first_name, last_name=last_name,
        job_title=job_title, company=company, created=True,
    )
