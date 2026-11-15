# Progress Tracker

Updated at the end of each phase. Legend: ✅ done · 🔄 in progress · ⏳ planned · ⛔ blocked

| Phase | Name | Owner | Reviewer | Status | Notes |
| :-: | :--- | :--- | :--- | :-: | :--- |
| 1 | Project foundation, infrastructure, contracts | Hoang | Trang | ✅ | Merged PR #1 & PR #2 (2-member plan) into `main`; tagged `v0.1.0` |
| 2A | SUT OrderBooker Core (5 modules + 20 seeded faults `F-01..F-20`) | Hoang | Trang | ✅ | Implemented real business logic across all 5 modules; all 20 seeded faults injectable via `FAULTS` switchboard; merged in PR #8 |
| 3 | EP / BVA / Decision Table engine + spec parser | Trang | Hoang | ✅ | Merged in PR #3: 49 generated tests (pricing 42, inventory 7), spec parser and engine fully working |
| 4 | AI synthesizer + AST guard + HITL | Hoang | Trang | ✅ | LLM Provider (Mock/Gemini), AST Syntax & Security Guard, HITL Review Service (approve/reject/edit diff), merged in PR #9 |
| 2B | SUT Web Storefront (`server.py` + `web_ui/`) + 18 baseline tests | Trang | Hoang | ✅ | Merged in PR #4: 5 pages + `shop.py` facade, 18 baseline tests, baseline coverage |
| 5 | Playwright E2E (3 workflows) | Trang | Hoang | ✅ | Merged in PR #5: 5 Page Objects, WF-01..03 (10 tests) + 3 generated workflows, seeded fault detection |
| 6A | Risk-based TCP + Git churn + coverage analyzer + APFD experiment | Hoang | Trang | ✅ | Risk model R(t)=0.35D+0.25C+0.25F+0.15U, Git churn analyzer, XML/JSON coverage parser, 4 ranking strategies, APFD evaluation, export integration with Phase 6B |
| 6B | HTML/Markdown test report exporter & Matplotlib charts | Trang | Hoang | ✅ | Merged in PR #6: 10-section Test Summary Report (MD + self-contained HTML), coverage + APFD charts |
| 7A | Backend REST API + WebSocket | Hoang | Trang | ✅ | Implemented real REST API endpoints (specs, generate combinatorial & AI, HITL review queue/approve/reject/edit, prioritized execution, coverage, reports, dashboard) & WebSocket live execution stream |
| 7B | Web Workbench UI | Trang | Hoang | ✅ | Merged in PR #7: Dashboard (KPIs, coverage + APFD charts with table views), spec upload & generation, HITL review with diff, prioritized run, report export; 6 Playwright tests all passing against real backend |
| 8 | CI/CD, Docker, packaging | Hoang | Trang | ✅ | Multi-stage Dockerfile, docker-compose.yml (AutoTestOpt Workbench + SUT OrderBooker), test_docker_packaging, GitHub Actions CI with Ruff format check and Docker build job |
| 9 | Measure real results & update final report / slides | Hoang & Trang | Cross-review | ✅ | Real experiment executed; results.json, IEEE 829 Markdown & HTML reports, Matplotlib figures generated; all 5 exit criteria met (95.7% line, 90.6% branch, APFD risk 0.670 > random 0.538, 20/20 faults detected); README & docs updated |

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
