"""
linkedin_playwright.py
──────────────────────
Local-only LinkedIn scraper using Playwright.

⚠️  IMPORTANT:
    - This file is NEVER deployed publicly.
    - LinkedIn ToS prohibits automated scraping.
    - Use only with your own account, at low frequency.
    - For the public demo, use mock_data.py instead.

Usage (with Poetry):
    poetry run python scraper/linkedin_playwright.py --query "Sales Director SaaS Paris" --limit 10
"""

import asyncio
import json
import re
import argparse
import logging
from dataclasses import dataclass, asdict
from typing import Optional

from playwright.async_api import async_playwright, Page, Browser

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"
LINKEDIN_SEARCH_URL = "https://www.linkedin.com/search/results/people/"


@dataclass
class RawProfile:
    full_name: str
    title: str
    company: str
    location: str
    linkedin_url: str
    connections: Optional[str] = None


async def login(page: Page, email: str, password: str) -> None:
    log.info("Navigating to LinkedIn login...")
    await page.goto(LINKEDIN_LOGIN_URL, wait_until="networkidle")
    await page.fill("#username", email)
    await page.fill("#password", password)
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/feed/**", timeout=15000)
    log.info("Login successful.")


async def search_people(page: Page, query: str, limit: int = 10) -> list[RawProfile]:
    encoded = query.replace(" ", "%20")
    url = f"{LINKEDIN_SEARCH_URL}?keywords={encoded}&origin=GLOBAL_SEARCH_HEADER"
    await page.goto(url, wait_until="networkidle")
    await asyncio.sleep(2)

    profiles: list[RawProfile] = []
    page_num = 1

    while len(profiles) < limit:
        log.info(f"Scraping page {page_num}...")
        cards = await page.query_selector_all(".reusable-search__result-container")

        if not cards:
            log.warning("No result cards found. Selector may have changed.")
            break

        for card in cards:
            if len(profiles) >= limit:
                break
            try:
                profile = await _extract_card(card)
                if profile:
                    profiles.append(profile)
                    log.info(f"  ✓ {profile.full_name} — {profile.title} @ {profile.company}")
            except Exception as e:
                log.debug(f"Skipping card: {e}")

        next_btn = await page.query_selector('button[aria-label="Next"]')
        if not next_btn or len(profiles) >= limit:
            break

        await next_btn.click()
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(2)
        page_num += 1

    return profiles


async def _extract_card(card) -> Optional[RawProfile]:
    name_el = await card.query_selector(".entity-result__title-text a span[aria-hidden='true']")
    title_el = await card.query_selector(".entity-result__primary-subtitle")
    company_el = await card.query_selector(".entity-result__secondary-subtitle")
    location_el = await card.query_selector(".entity-result__tertiary-subtitle")
    link_el = await card.query_selector(".app-aware-link")

    if not name_el:
        return None

    name = (await name_el.inner_text()).strip()
    title = (await title_el.inner_text()).strip() if title_el else ""
    company = (await company_el.inner_text()).strip() if company_el else ""
    location = (await location_el.inner_text()).strip() if location_el else ""
    url = await link_el.get_attribute("href") if link_el else ""
    url = re.sub(r"\?.*", "", url or "")

    return RawProfile(full_name=name, title=title, company=company, location=location, linkedin_url=url)


async def run(query: str, limit: int, email: str, password: str, output_file: str = "leads_raw.json"):
    async with async_playwright() as p:
        browser: Browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()
        await login(page, email, password)
        profiles = await search_people(page, query, limit)
        await browser.close()

    result = [asdict(p) for p in profiles]
    with open(output_file, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    log.info(f"✅ Saved {len(result)} profiles to {output_file}")
    return result


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="Sales Director SaaS")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    email = os.getenv("LINKEDIN_EMAIL") or input("LinkedIn email: ")
    password = os.getenv("LINKEDIN_PASSWORD") or input("LinkedIn password: ")
    asyncio.run(run(args.query, args.limit, email, password))
