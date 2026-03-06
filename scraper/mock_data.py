"""
mock_data.py
────────────
Generates realistic fake LinkedIn profiles for demo purposes.
Used instead of real scraping in the public demo.
"""

import random
from faker import Faker
from typing import Optional
from dataclasses import dataclass, asdict

fake = Faker(["en_US", "fr_FR"])

TITLES = [
    "Sales Director", "VP of Sales", "Head of Business Development",
    "Account Executive", "Sales Manager", "Chief Revenue Officer",
    "Commercial Director", "Enterprise Account Manager",
    "Director of Partnerships", "Regional Sales Manager",
]

INDUSTRIES = [
    "SaaS", "FinTech", "MarTech", "B2B Software", "Cloud Infrastructure",
    "CyberSecurity", "HR Tech", "PropTech", "EdTech", "HealthTech",
]

COMPANIES = [
    "Salesforce", "HubSpot", "Pipedrive", "Outreach", "Apollo",
    "Lemlist", "Lusha", "ZoomInfo", "Gong", "Chorus", "Clari",
    "Drift", "Intercom", "Segment", "Mixpanel",
]

LOCATIONS = [
    "Paris, Île-de-France", "London, England", "New York, NY",
    "Berlin, Germany", "Amsterdam, Netherlands", "Barcelona, Spain",
    "San Francisco, CA", "Toronto, Canada", "Stockholm, Sweden",
]


@dataclass
class LinkedInProfile:
    full_name: str
    title: str
    company: str
    location: str
    industry: str
    linkedin_url: str
    connections: int
    email: Optional[str] = None
    email_confidence: Optional[int] = None
    hubspot_id: Optional[str] = None
    status: str = "scraped"


def generate_profiles(n: int = 10, query: str = "Sales Director SaaS") -> list[dict]:
    profiles = []
    for _ in range(n):
        first = fake.first_name()
        last = fake.last_name()
        profile = LinkedInProfile(
            full_name=f"{first} {last}",
            title=random.choice(TITLES),
            company=random.choice(COMPANIES),
            location=random.choice(LOCATIONS),
            industry=random.choice(INDUSTRIES),
            linkedin_url=f"https://linkedin.com/in/{first.lower()}-{last.lower()}-{random.randint(100,999)}",
            connections=random.randint(200, 3000),
        )
        profiles.append(asdict(profile))
    return profiles


if __name__ == "__main__":
    from rich import print
    for p in generate_profiles(3):
        print(p)
