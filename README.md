# AutoTestOpt — Automated Test Generation and Test Optimization System

> Software Engineering course project — **Group 5 / Topic 5**
> Thai Nguyen University of Information and Communication Technology (ICTU) — Instructor: PhD. Nguyen Thanh Hai

![status](https://img.shields.io/badge/status-phase%201%20done-green) ![python](https://img.shields.io/badge/python-3.12-informational) ![license](https://img.shields.io/badge/license-academic-lightgrey)

## 1. Overview

**AutoTestOpt** automatically generates and optimizes software tests. It is evaluated on a purpose-built
**System Under Test (SUT) — OrderBooker**, a modular e-commerce application with **20 seeded faults (F-01 … F-20)**.

Core capabilities (Topic 5 requirements):

| # | Capability | Technique / Tool |
| :-: | :--- | :--- |
| 1 | Black-box test design | Equivalence Partitioning (EP), 6-point Boundary Value Analysis (BVA), Decision Tables (DT) |
| 2 | Unit test generation | `pytest` files generated from specs and from an LLM (Gemini / offline mock) |
| 3 | Safe AI usage | AST guard + **mandatory Human-in-the-Loop (HITL) review** before any AI test can run |
| 4 | UI automation | Playwright — 3 business workflows (login & lockout, cart/coupon/checkout, admin refund) |
| 5 | Test prioritization | Risk score from defect history + Git churn; quality measured by **APFD** |
| 6 | Coverage & reporting | Line & branch coverage (`coverage.py`), before/after charts, HTML/Markdown test report |

## 2. Team (Group 5)

| Member | Student ID | Role & Assigned Phases |
| :--- | :--- | :--- |
| **Nguyen Dai Hoang** | DTC235210024 | Tech Lead / Platform, SUT Core, AI-HITL, Risk TCP & DevOps (Phases 1, 2A, 4, 6A, 7A, 8, 9) |
| **Tran Thi Huyen Trang** | DTC235340026 | Test Generation, SUT Web/Baseline QA, Playwright E2E & Web Workbench (Phases 3, 2B, 5, 6B, 7B, 9) |

## 3. Project Plan & Roadmap

Shared interfaces between phases are frozen in **[docs/CONTRACTS.md](docs/CONTRACTS.md)**; progress is tracked in **[docs/PROGRESS.md](docs/PROGRESS.md)**.

The full, detailed implementation plan (phases, owners, contracts between phases, definition of done,
16-day roadmap, risks) is in **[docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)**.

| Phase | Name | Owner | Reviewer | Status |
| :-: | :--- | :--- | :--- | :-: |
| 1 | Project foundation, infrastructure, contracts & CI | Hoang | Trang | ✅ Done (in review) |
| 2A | SUT OrderBooker Core (5 Python modules + 20 seeded faults `F-01..F-20`) | Hoang | Trang | ⏳ Planned |
| 3 | EP / 6-point BVA / Decision Table engine + spec parser | Trang | Hoang | ⏳ Planned |
| 4 | AI synthesizer + AST guard + HITL review service | Hoang | Trang | ⏳ Planned |
| 2B | SUT Web Storefront (`server.py` + `web_ui/`) + 18 baseline tests | Trang | Hoang | ⏳ Planned |
| 5 | Playwright E2E (3 workflows) + workflow generator | Trang | Hoang | ⏳ Planned |
| 6A | Risk-based TCP + Git churn + coverage analyzer + APFD experiment | Hoang | Trang | ⏳ Planned |
| 6B | HTML/Markdown test report exporter & Matplotlib charts | Trang | Hoang | ⏳ Planned |
| 7A | Backend REST API + WebSocket live progress | Hoang | Trang | ⏳ Planned |
| 7B | Web Workbench SPA UI + HITL diff review editor | Trang | Hoang | ⏳ Planned |
| 8 | CI/CD expansion, Docker packaging & release `v1.0.0` | Hoang | Trang | ⏳ Planned |
| 9 | Measure real experimental results & update final report / slides | Hoang & Trang | Cross-review | ⏳ Planned |

## 4. Planned Architecture

```
autotestopt-system/
├── app/                 # AutoTestOpt platform (FastAPI, engine, API, web workbench)
├── sut_orderbooker/     # System Under Test + fault injection (FAULTS=F01,F05,...)
├── specs/               # YAML specifications that drive test generation
├── tests/               # platform / baseline_manual / generated_unit / e2e_playwright
├── experiments/         # fault matrix, APFD, coverage before/after
├── docs/                # PROJECT_PLAN.md, CONTRACTS.md, TDD_LOG.md, PROGRESS.md
└── .github/workflows/   # CI pipeline
```

Data flow: **Parse Spec → Generate Tests (EP/BVA/DT + AI) → HITL Review → Prioritize & Execute → Coverage & Report**.

## 5. Getting Started

```powershell
git clone https://github.com/davidhevn/Automated-Test-Generation-and-Test-Optimization-System-.git
cd Automated-Test-Generation-and-Test-Optimization-System-
py -3.12 -m venv .venv ; .venv\Scripts\activate
pip install -r requirements-dev.txt ; playwright install chromium
copy .env.example .env
ruff check . ; pytest -m platform --cov=app --cov-branch
uvicorn app.main:app --reload      # http://127.0.0.1:8000/docs
```

> The default LLM provider is an **offline mock** (`LLM_PROVIDER=mock`), so no API key is needed.
> Set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in `.env` to use Gemini.

## 6. Contribution Workflow

- Feature-branch + Pull Request; **no direct pushes to `main`**; peer review (`Hoang ↔ Trang`); CI must pass.
- Branch names: `feat/<phase>-<short-name>`; commits follow **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`, `ci:` …).
- Follow TDD (Red → Green → Refactor) and log cycles in `docs/TDD_LOG.md`.
- Details: see [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md), section 3.

## 7. Academic Integrity

AI tools used during development are declared in the project report (Appendix D) in accordance with the course requirements.
