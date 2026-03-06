# 🚀 Automated Prospecting Pipeline

> LinkedIn search → Data extraction → Email lookup → HubSpot CRM entry

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![Poetry](https://img.shields.io/badge/Poetry-1.8+-blueviolet.svg)](https://python-poetry.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![Playwright](https://img.shields.io/badge/Playwright-1.43+-purple.svg)](https://playwright.dev)
[![Ruff](https://img.shields.io/badge/Linter-Ruff-orange.svg)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📊 Results

| Metric | Before | After |
|---|---|---|
| Time/rep/week | ~18h | ~3h |
| Weekly outreach volume | ~50 leads | ~150 leads |
| Data entry errors | High | Near zero |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                    n8n Orchestrator                 │
│  (Cron trigger → pipeline steps → error handling)  │
└──────────────────────┬──────────────────────────────┘
                       │
          ┌────────────▼────────────┐
          │   LinkedIn Scraper      │
          │   (Playwright / Mock)   │
          └────────────┬────────────┘
                       │  raw profiles
          ┌────────────▼────────────┐
          │   Hunter.io Enrichment  │
          │   (email lookup + score)│
          └────────────┬────────────┘
                       │  enriched leads
          ┌────────────▼────────────┐
          │   HubSpot CRM Writer    │
          │   (contact + activity)  │
          └────────────┬────────────┘
                       │
          ┌────────────▼────────────┐
          │   FastAPI Dashboard     │
          │   (live pipeline view)  │
          └─────────────────────────┘
```

---

## 📁 Project Structure

```
prospecting-automation/
├── scraper/
│   ├── linkedin_playwright.py   # Local Playwright scraper (⚠️ NOT for public deploy)
│   └── mock_data.py             # Realistic mock data generator (for demo)
├── enrichment/
│   └── hunter_client.py         # Hunter.io API email lookup
├── crm/
│   └── hubspot_client.py        # HubSpot API contact creation
├── pipeline/
│   └── orchestrator.py          # Full pipeline runner
├── n8n/
│   └── workflow.json            # n8n workflow (importable)
├── dashboard/
│   ├── app.py                   # FastAPI app
│   └── templates/
│       └── index.html           # Live dashboard UI
├── tests/
│   └── test_pipeline.py
├── pyproject.toml               # ← Poetry: dépendances + config outils
├── poetry.lock                  # ← généré automatiquement, à commiter
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## ⚙️ Setup with Poetry

### 1. Install Poetry (once on your machine)

```bash
# Mac / Linux
curl -sSL https://install.python-poetry.org | python3 -

# Windows (PowerShell)
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -

# Verify
poetry --version
```

### 2. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/prospecting-automation
cd prospecting-automation

# Install all dependencies (creates virtualenv automatically)
poetry install

# Install Playwright browser
poetry run playwright install chromium
```

### 3. Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 4. Run in Demo Mode (mock data, no LinkedIn)

```bash
poetry run python pipeline/orchestrator.py --mode demo
```

### 5. Run Dashboard

```bash
poetry run uvicorn dashboard.app:app --reload --port 8000
# Open http://localhost:8000
```

### 6. Run Tests

```bash
poetry run pytest

# With coverage
poetry run pytest --cov=. --cov-report=term-missing
```

### 7. Lint & Type Check

```bash
poetry run ruff check .
poetry run mypy .
```

---

## 🐳 Docker

```bash
docker-compose up --build
# Dashboard → http://localhost:8000
```

---

## 🔑 API Keys Required

| Service | Purpose | Free Tier |
|---|---|---|
| [Hunter.io](https://hunter.io) | Email lookup | 25 req/month |
| [HubSpot](https://developers.hubspot.com) | CRM write | Free developer account |
| LinkedIn | Scraping | ⚠️ Use with personal account locally |

---

## ⚠️ Legal & Ethical Notes

- **LinkedIn scraping** violates LinkedIn's ToS. Playwright is used **locally only**.
- The **public demo** uses realistic mock data — no real scraping.
- Always obtain consent before cold outreach.

---

## 🛠️ Tech Stack

- **Python 3.11+** + **Poetry** — language & dependency management
- **Playwright** — browser automation (local)
- **FastAPI** — dashboard backend
- **Hunter.io API** — email enrichment
- **HubSpot API v3** — CRM integration
- **n8n** — workflow orchestration
- **Ruff** — linting & formatting
- **Docker** — containerization

---

## 📄 License

MIT
