# Progress Tracker

Updated at the end of each phase. Legend: ✅ done · 🔄 in progress · ⏳ planned · ⛔ blocked

| Phase | Name | Owner | Reviewer | Status | Notes |
| :-: | :--- | :--- | :--- | :-: | :--- |
| 1 | Project foundation, infrastructure, contracts | Hoang | Trang | ✅ | Merged PR #1 & PR #2 (2-member plan) into `main`; tagged `v0.1.0` |
| 2A | SUT OrderBooker Core (5 modules + 20 seeded faults `F-01..F-20`) | Hoang | Trang | ✅ | Implemented real business logic across all 5 modules; all 20 seeded faults injectable via `FAULTS` switchboard; 309/309 tests passing (baseline manual, combinatorial generated unit, e2e playwright, platform) |
| 3 | EP / BVA / Decision Table engine + spec parser | Trang | Hoang | 🔄 | Done on `feat/p3-combinatorial-engine`, awaiting review: 49 tests generated (pricing 42, inventory 7), 40 platform tests; generated suite will pass once 2A replaces the stubs |
| 4 | AI synthesizer + AST guard + HITL | Hoang | Trang | ✅ | LLM Provider (Mock/Gemini), AST Syntax & Security Guard, HITL Review Service (approve/reject/edit diff), 26 platform tests + 26 generated white-box tests |
| 2B | SUT Web Storefront (`server.py` + `web_ui/`) + 18 baseline tests | Trang | Hoang | 🔄 | Done on `feat/p2b-sut-web-and-baseline`: 5 pages + `shop.py` facade, 31 platform tests on a reference SUT. Baseline tests and `baseline_coverage.json` need 2A; wiring assumptions in CONTRACTS 4.10 |
| 5 | Playwright E2E (3 workflows) | Trang | Hoang | 🔄 | Done on `feat/p5-playwright-e2e`: 5 Page Objects, WF-01..03 (10 tests) + 3 generated from `specs/workflows.yaml`; 13/13 green ×5 runs on the reference SUT. Fault checks F-12/F-14/F-18 need 2A |
| 6A | Risk-based TCP + Git churn + coverage analyzer + APFD experiment | Hoang | Trang | ⏳ | |
| 6B | HTML/Markdown test report exporter & Matplotlib charts | Trang | Hoang | 🔄 | Done on `feat/p6b-report-exporter`: 10-section Test Summary Report (MD + self-contained HTML), coverage + APFD charts, 16 tests. Input schema proposed in CONTRACTS 4.12 — waits for 6A `results.json` |
| 7A | Backend REST API + WebSocket | Hoang | Trang | ⏳ | Endpoints already stubbed (501) in `app/api/` |
| 7B | Web Workbench UI | Trang | Hoang | 🔄 | Done on `feat/p7b-web-workbench`: Dashboard (KPIs, coverage + APFD charts with table views), spec upload & generation, HITL review with diff, prioritized run, report export; 6 Playwright tests. Runs on demo data until 7A (API shapes in CONTRACTS 4.13) |
| 8 | CI/CD, Docker, packaging | Hoang | Trang | ⏳ | Basic lint + platform-test CI already exists |
| 9 | Measure real results & update final report / slides | Hoang & Trang | Cross-review | ⏳ | |

## Phase 1 hand-off checklist
- [x] Repository skeleton and package layout per `docs/CONTRACTS.md` section 4.1
- [x] `pyproject.toml` (pytest markers, coverage with branches, ruff), pinned requirements
- [x] `config.py`, `db.py`, six ORM tables + Pydantic schemas
- [x] `interfaces.py` (`Technique`, `ReviewStatus`, `GeneratedTest`, `LLMProvider`, `ReviewRequiredError`)
- [x] FastAPI skeleton: `/api/health` + all section 4.7 endpoints stubbed with HTTP 501
- [x] SUT stubs with final signatures, `errors.py`, `faults.py` (fault switchboard)
- [x] Example spec `specs/pricing.spec.yaml` (2 functions, full 18-rule decision table)
- [x] Platform tests (122 passed, 100% coverage), `docs/TDD_LOG.md`, CI skeleton, PR template, `CONTRIBUTING.md`
- [x] Merged PR #1 → merge → tag `v0.1.0` → start Phases 2A & 3 in parallel
