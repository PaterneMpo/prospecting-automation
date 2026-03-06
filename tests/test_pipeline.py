"""
test_pipeline.py
────────────────
Unit tests. Run with: poetry run pytest
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_mock_generates_correct_count():
    from scraper.mock_data import generate_profiles
    assert len(generate_profiles(n=5)) == 5


def test_mock_profile_has_required_fields():
    from scraper.mock_data import generate_profiles
    p = generate_profiles(n=1)[0]
    for field in ["full_name", "title", "company", "location", "linkedin_url", "status"]:
        assert field in p


def test_mock_profile_status_is_scraped():
    from scraper.mock_data import generate_profiles
    assert all(p["status"] == "scraped" for p in generate_profiles(n=3))


def test_mock_email_returns_result():
    from enrichment.hunter_client import mock_find_email
    result = mock_find_email("Alice", "Durand", "Salesforce")
    assert result.email and "@" in result.email
    assert 0 <= result.confidence <= 100


def test_mock_email_domain_uses_company():
    from enrichment.hunter_client import mock_find_email
    result = mock_find_email("Bob", "Martin", "HubSpot")
    assert "hubspot.com" in result.email


def test_domain_guesser():
    from enrichment.hunter_client import HunterClient

    class FakeClient(HunterClient):
        def __init__(self):
            self.api_key = "fake"

    c = FakeClient()
    assert c._domain_from_company("Salesforce") == "salesforce.com"
    assert c._domain_from_company("My Company Inc") == "mycompany.com"


def test_mock_crm_returns_contact():
    from crm.hubspot_client import mock_upsert_contact
    contact = mock_upsert_contact(
        email="alice@test.com", first_name="Alice", last_name="Test",
        job_title="VP Sales", company="Acme",
    )
    assert contact.id and contact.email == "alice@test.com" and contact.created


def test_demo_pipeline_runs():
    import os
    os.makedirs("run_logs", exist_ok=True)
    from pipeline.orchestrator import run_pipeline
    result = run_pipeline(mode="demo", query="Sales Manager", count=3)
    assert result.total_scraped == 3
    assert result.total_enriched == 3
    assert result.total_crm_written == 3
    assert result.success_rate == 100.0


def test_demo_pipeline_result_structure():
    import os
    os.makedirs("run_logs", exist_ok=True)
    from pipeline.orchestrator import run_pipeline
    result = run_pipeline(mode="demo", count=2)
    assert all(l["status"] == "crm_added" and l["hubspot_id"] for l in result.leads)
