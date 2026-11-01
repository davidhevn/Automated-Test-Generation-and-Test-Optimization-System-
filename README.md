# AutoTestOpt — Automated Test Generation and Test Optimization System

> Software Engineering course project — **Group 5 / Topic 5**
> Thai Nguyen University of Information and Communication Technology (ICTU) — Instructor: PhD. Nguyen Thanh Hai

![status](https://img.shields.io/badge/status-phase%201%20done-green) ![python](https://img.shields.io/badge/python-3.12-informational) ![license](https://img.shields.io/badge/license-academic-lightgrey)

## 1. Overview

**AutoTestOpt** automatically generates and optimizes software tests. It is evaluated on a purpose-built
**System Under Test (SUT) — OrderBooker**, a small e-commerce application with **20 seeded faults (F-01 … F-20)**.

Core capabilities (Topic 5 requirements):

| # | Capability | Technique / Tool |
| :-: | :--- | :--- |
| 1 | Black-box test design | Equivalence Partitioning (EP), 6-point Boundary Value Analysis (BVA), Decision Tables (DT) |
| 2 | Unit test generation | `pytest` files generated from specs and from an LLM (Gemini / offline mock) |
| 3 | Safe AI usage | AST guard + **mandatory Human-in-the-Loop (HITL) review** before any AI test can run |
| 4 | UI automation | Playwright — 3 business workflows (login & lockout, cart/coupon/checkout, admin refund) |
| 5 | Test prioritization | Risk score from defect history + Git churn; quality measured by **APFD** |
| 6 | Coverage & reporting | Line & branch coverage (`coverage.py`), before/after charts, HTML/Markdown test report |

## 2. Team

| Member | Student ID | Role |
| :--- | :--- | :--- |
| Nguyen Dai Hoang | DTC235210024 | Tech Lead / Platform & Integration (Phase 1, 4, 7A, 8) |
| Nguyen Thanh Trung | DTC235210057 | SUT & Experiment Engineer (Phase 2, 6) |
| Tran Thi Huyen Trang | DTC235340026 | Test Generation & UI Engineer (Phase 3, 5, 7B) |

## 3. Project Plan

Shared interfaces between phases are frozen in **[docs/CONTRACTS.md](docs/CONTRACTS.md)**; progress is tracked in **[docs/PROGRESS.md](docs/PROGRESS.md)**.

The full, detailed implementation plan (phases, owners, contracts between phases, definition of done,
schedule, risks) is in **[docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)**.

| Phase | Name | Owner | Status |
| :-: | :--- | :--- | :-: |
| 1 | Project foundation, infrastructure, contracts | Hoang | ✅ Done (in review) |
| 2 | SUT OrderBooker + 20 seeded faults + baseline tests | Trung | ⏳ Planned |
| 3 | EP / BVA / Decision Table engine + spec parser | Trang | ⏳ Planned |
| 4 | AI synthesizer + AST guard + HITL | Hoang | ⏳ Planned |
| 5 | Playwright E2E (3 workflows) | Trang | ⏳ Planned |
| 6 | Risk-based TCP + Git churn + coverage + APFD experiment | Trung | ⏳ Planned |
| 7A | Backend REST API + WebSocket | Hoang | ⏳ Planned |
| 7B | Web Workbench UI | Trang | ⏳ Planned |
| 8 | CI/CD, Docker, packaging | Hoang | ⏳ Planned |
| 9 | Measure real results & update final report | All | ⏳ Planned |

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

- Feature-branch + Pull Request; **no direct pushes to `main`**; at least one reviewer; CI must pass.
- Branch names: `feat/<phase>-<short-name>`; commits follow **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`, `ci:` …).
- Follow TDD (Red → Green → Refactor) and log cycles in `docs/TDD_LOG.md`.
- Details: see [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md), section 3.

## 7. Academic Integrity

AI tools used during development are declared in the project report (Appendix D) in accordance with the course requirements.
