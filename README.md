# AutoTestOpt — Automated Test Generation and Test Optimization System

> Software Engineering course project — **Group 5 / Topic 5**
> Thai Nguyen University of Information and Communication Technology (ICTU) — Instructor: PhD. Nguyen Thanh Hai

![status](https://img.shields.io/badge/status-all%20phases%20done%20%E2%9C%85-brightgreen) ![python](https://img.shields.io/badge/python-3.12-informational) ![tests](https://img.shields.io/badge/tests-378%20passed-success) ![deploy](https://img.shields.io/badge/live-autotestopt.ap.vn-blue) ![license](https://img.shields.io/badge/license-academic-lightgrey)

> 🌐 **Live Production Workbench:** **[https://autotestopt.ap.vn](https://autotestopt.ap.vn/)**  
> 📖 **Interactive API Docs (Swagger):** **[https://autotestopt.ap.vn/docs](https://autotestopt.ap.vn/docs)**  
> ☁️ **Hosted on:** Cloudflare Containers + Workers (`autotestopt.ap.vn`)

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
| 1 | Project foundation, infrastructure, contracts & CI | Hoang | Trang | ✅ Merged PR #1 & #2 |
| 2A | SUT OrderBooker Core (5 Python modules + 20 seeded faults `F-01..F-20`) | Hoang | Trang | ✅ Merged PR #8 |
| 3 | EP / 6-point BVA / Decision Table engine + spec parser | Trang | Hoang | ✅ Merged PR #3 |
| 4 | AI synthesizer + AST guard + HITL review service | Hoang | Trang | ✅ Merged PR #9 |
| 2B | SUT Web Storefront (`server.py` + `web_ui/`) + 18 baseline tests | Trang | Hoang | ✅ Merged PR #4 |
| 5 | Playwright E2E (3 workflows) + workflow generator | Trang | Hoang | ✅ Merged PR #5 |
| 6A | Risk-based TCP + Git churn + coverage analyzer + APFD experiment | Hoang | Trang | ✅ Merged PR #10 |
| 6B | HTML/Markdown test report exporter & Matplotlib charts | Trang | Hoang | ✅ Merged PR #6 |
| 7A | Backend REST API + WebSocket live progress | Hoang | Trang | ✅ Merged PR #11 |
| 7B | Web Workbench SPA UI + HITL diff review editor | Trang | Hoang | ✅ Merged PR #7 |
| 8 | CI/CD expansion, Docker packaging & release | Hoang | Trang | ✅ Merged PR #12 |
| 9 | Measure real experimental results & update final report / slides | Hoang & Trang | Cross-review | ✅ Completed |

## 4. Key Experimental Results (Topic 5 Exit Criteria)

Results obtained from real test execution and prioritized risk ranking (`experiments/reports/test_report.md`):

| Evaluation Metric | Baseline Manual | Optimized Suite | Improvement / Result | Exit Criteria |
| :--- | :---: | :---: | :---: | :---: |
| **Line Coverage** | 50.0% | **95.7%** | **+45.7 pts** | Target $\ge$ 80% (MET) |
| **Branch Coverage** | 32.8% | **90.6%** | **+57.8 pts** | Target $\ge$ 70% (MET) |
| **APFD (Risk-based)** | 0.538 (random) | **0.670** | **+0.132 vs Random** | Risk > Random (MET) |
| **Fault Detection Rate** | 6 / 20 (30%) | **20 / 20 (100%)** | **All 20 faults detected** | 20 / 20 (MET) |
| **Golden SUT Failures** | 0 | **0** | **100% Passing** | 0 failures (MET) |

- **Generated Summary Reports**:
  - IEEE 829 Markdown: [`experiments/reports/test_report.md`](experiments/reports/test_report.md)
  - Self-contained HTML: [`experiments/reports/test_report.html`](experiments/reports/test_report.html)
  - Figures: [`coverage_before_after.png`](experiments/reports/figures/coverage_before_after.png) & [`apfd_curves.png`](experiments/reports/figures/apfd_curves.png)

## 5. Architecture

```
autotestopt-system/
├── app/                    # AutoTestOpt platform (FastAPI, engine, API, web workbench)
├── sut_orderbooker/        # System Under Test + fault injection (FAULTS=F01,F05,...)
├── specs/                  # YAML specifications that drive test generation
├── tests/                  # platform / baseline_manual / generated_unit / e2e_playwright
├── experiments/            # fault matrix, APFD, coverage before/after
├── docs/                   # PROJECT_PLAN.md, CONTRACTS.md, TDD_LOG.md, PROGRESS.md
├── src/worker.ts           # Cloudflare Worker + Durable Object proxy to FastAPI container
├── cloudflare.config.ts    # Cloudflare Containers & Workers deployment config
├── Dockerfile.cloudflare   # Slim production container image for Cloudflare
└── .github/workflows/      # CI/CD pipeline (Ruff + Pytest + Docker check)
```

Data flow: **Parse Spec → Generate Tests (EP/BVA/DT + AI) → HITL Review → Real Execution & Risk Prioritization → Coverage & IEEE 829 Report**.

## 6. Getting Started (Local Development)

```powershell
git clone https://github.com/davidhevn/Automated-Test-Generation-and-Test-Optimization-System-.git
cd Automated-Test-Generation-and-Test-Optimization-System-
py -3.12 -m venv .venv ; .venv\Scripts\activate
pip install -r requirements-dev.txt ; playwright install chromium
copy .env.example .env
uvicorn app.main:app --reload      # http://127.0.0.1:8000/docs
```

### One-Click Verification & Test Suite Runner

To run all tests, measure code coverage, check linting, and generate reports:
```cmd
run_all.bat
```
Or with PowerShell:
```powershell
.\scripts\run_all.ps1
```

> The default LLM provider is an **offline mock** (`LLM_PROVIDER=mock`), so no API key is needed.
> Set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in `.env` to use Gemini.

## 7. Production Deployment (Cloudflare Containers)

The production workbench is containerized with `Dockerfile.cloudflare` and deployed to **Cloudflare Containers + Workers** with custom domain routing on `https://autotestopt.ap.vn`:

```powershell
npm install
# Provide GEMINI_API_KEY in .env or --secrets-file
npx cf deploy
```

## 8. Contribution Workflow

- Feature-branch + Pull Request; **no direct pushes to `main`**; peer review (`Hoang ↔ Trang`); CI must pass.
- Branch names: `feat/<phase>-<short-name>`; commits follow **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`, `ci:` …).
- Follow TDD (Red → Green → Refactor) and log cycles in `docs/TDD_LOG.md`.
- Details: see [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md), section 3.

## 9. Academic Integrity

AI tools used during development are declared in the project report (Appendix D) in accordance with the course requirements.
