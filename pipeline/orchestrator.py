"""
orchestrator.py
───────────────
Full pipeline runner.

Modes:
  --mode demo   → mock data (safe, public demo)
  --mode live   → real Playwright (local only)

Usage:
  poetry run python pipeline/orchestrator.py --mode demo --count 10
  # or via the registered script:
  poetry run pipeline --mode demo --count 10
"""

import asyncio
import argparse
import logging
import os
import json
import time
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional

from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

load_dotenv()
console = Console()
log = logging.getLogger(__name__)
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)


@dataclass
class PipelineResult:
    run_id: str
    started_at: str
    finished_at: Optional[str] = None
    mode: str = "demo"
    query: str = ""
    total_scraped: int = 0
    total_enriched: int = 0
    total_crm_written: int = 0
    leads: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        if self.total_scraped == 0:
            return 0.0
        return round(self.total_crm_written / self.total_scraped * 100, 1)


def step_scrape(mode: str, query: str, count: int) -> list[dict]:
    if mode == "demo":
        from scraper.mock_data import generate_profiles
        return generate_profiles(n=count, query=query)
    else:
        from scraper.linkedin_playwright import run as linkedin_run
        email = os.getenv("LINKEDIN_EMAIL") or input("LinkedIn email: ")
        password = os.getenv("LINKEDIN_PASSWORD") or input("LinkedIn password: ")
        return asyncio.run(linkedin_run(query, count, email, password))


def step_enrich(profile: dict, mode: str) -> dict:
    parts = profile["full_name"].split(" ", 1)
    first, last = parts[0], parts[1] if len(parts) > 1 else ""

    if mode == "demo":
        from enrichment.hunter_client import mock_find_email
        result = mock_find_email(first, last, profile["company"])
    else:
        from enrichment.hunter_client import HunterClient
        result = HunterClient().find_email(first, last, profile["company"])

    profile.update({
        "email": result.email,
        "email_confidence": result.confidence,
        "email_status": result.status,
        "status": "enriched",
    })
    return profile


def step_crm(profile: dict, mode: str) -> dict:
    if not profile.get("email"):
        profile["status"] = "skipped_no_email"
        return profile

    parts = profile["full_name"].split(" ", 1)
    first, last = parts[0], parts[1] if len(parts) > 1 else ""
    kwargs = dict(
        email=profile["email"], first_name=first, last_name=last,
        job_title=profile.get("title", ""), company=profile.get("company", ""),
        linkedin_url=profile.get("linkedin_url"),
    )

    if mode == "demo":
        from crm.hubspot_client import mock_upsert_contact
        contact = mock_upsert_contact(**kwargs)
    else:
        from crm.hubspot_client import HubSpotClient
        contact = HubSpotClient().upsert_contact(**kwargs)

    profile.update({"hubspot_id": contact.id, "hubspot_created": contact.created, "status": "crm_added"})
    return profile


def run_pipeline(mode: str = "demo", query: str = "Sales Director SaaS", count: int = 10) -> PipelineResult:
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    result = PipelineResult(run_id=run_id, started_at=datetime.now().isoformat(), mode=mode, query=query)

    console.rule(f"[bold cyan]Pipeline Run: {run_id}[/bold cyan]")
    console.print(f"Mode: [bold]{mode}[/bold] | Query: [bold]{query}[/bold] | Count: {count}\n")

    # Step 1 — Scrape
    console.print("[yellow]Step 1/3 — Scraping profiles...[/yellow]")
    try:
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as p:
            task = p.add_task("Scraping...", total=None)
            profiles = step_scrape(mode, query, count)
            p.update(task, completed=True)
        result.total_scraped = len(profiles)
        console.print(f"  ✅ {result.total_scraped} profiles scraped\n")
    except Exception as e:
        result.errors.append(f"Scrape failed: {e}")
        result.finished_at = datetime.now().isoformat()
        return result

    # Step 2 — Enrich
    console.print("[yellow]Step 2/3 — Email enrichment...[/yellow]")
    enriched = []
    for i, profile in enumerate(profiles, 1):
        try:
            time.sleep(0.1)
            enriched.append(step_enrich(profile, mode))
            result.total_enriched += 1
        except Exception as e:
            result.errors.append(f"Enrich failed for {profile.get('full_name')}: {e}")
            enriched.append(profile)
        console.print(f"  [{i}/{len(profiles)}] {profile['full_name']} → {profile.get('email', 'not found')}")
    console.print(f"\n  ✅ {result.total_enriched} emails found\n")

    # Step 3 — CRM
    console.print("[yellow]Step 3/3 — Writing to HubSpot CRM...[/yellow]")
    final = []
    for profile in enriched:
        try:
            final.append(step_crm(profile, mode))
            if profile.get("status") == "crm_added":
                result.total_crm_written += 1
        except Exception as e:
            result.errors.append(f"CRM failed for {profile.get('full_name')}: {e}")
            final.append(profile)

    result.leads = final
    result.finished_at = datetime.now().isoformat()

    # Summary
    table = Table(title="Pipeline Summary", show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold white")
    for k, v in [
        ("Run ID", run_id), ("Mode", mode),
        ("Scraped", str(result.total_scraped)),
        ("Emails found", str(result.total_enriched)),
        ("CRM entries", str(result.total_crm_written)),
        ("Success rate", f"{result.success_rate}%"),
    ]:
        table.add_row(k, v)
    console.print(table)

    os.makedirs("run_logs", exist_ok=True)
    with open(f"run_logs/{run_id}.json", "w") as f:
        json.dump(asdict(result), f, indent=2, ensure_ascii=False)

    return result


def cli_entry() -> None:
    """Entry point registered in pyproject.toml [tool.poetry.scripts]."""
    parser = argparse.ArgumentParser(description="Run the prospecting pipeline")
    parser.add_argument("--mode", choices=["demo", "live"], default="demo")
    parser.add_argument("--query", default="Sales Director SaaS")
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    run_pipeline(mode=args.mode, query=args.query, count=args.count)


if __name__ == "__main__":
    cli_entry()
