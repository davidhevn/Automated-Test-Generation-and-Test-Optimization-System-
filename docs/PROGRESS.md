# Progress Tracker

Updated at the end of each phase. Legend: ✅ done · 🔄 in progress · ⏳ planned · ⛔ blocked

| Phase | Name | Owner | Status | Notes |
| :-: | :--- | :--- | :-: | :--- |
| 1 | Project foundation, infrastructure, contracts | Hoang | ✅ | Branch `feat/p1-project-foundation`; awaiting review by Trung, then tag `v0.1.0` |
| 2 | SUT OrderBooker + 20 seeded faults + baseline tests | Trung | ⏳ | Stubs + `faults.py` + `errors.py` are ready in `sut_orderbooker/` |
| 3 | EP / BVA / Decision Table engine + spec parser | Trang | ⏳ | Example spec: `specs/pricing.spec.yaml`; interfaces: `app/engine/interfaces.py` |
| 4 | AI synthesizer + AST guard + HITL | Hoang | ⏳ | |
| 5 | Playwright E2E (3 workflows) | Trang | ⏳ | Needs SUT web UI from Phase 2 |
| 6 | Risk-based TCP + Git churn + coverage + APFD experiment | Trung | ⏳ | |
| 7A | Backend REST API + WebSocket | Hoang | ⏳ | Endpoints already stubbed (501) in `app/api/` |
| 7B | Web Workbench UI | Trang | ⏳ | Placeholder page in `app/web/index.html` |
| 8 | CI/CD, Docker, packaging | Hoang | ⏳ | Basic lint + platform-test CI already exists |
| 9 | Measure real results & update final report | All | ⏳ | |

## Phase 1 hand-off checklist
- [x] Repository skeleton and package layout per `docs/CONTRACTS.md` section 4.1
- [x] `pyproject.toml` (pytest markers, coverage with branches, ruff), pinned requirements
- [x] `config.py`, `db.py`, six ORM tables + Pydantic schemas
- [x] `interfaces.py` (`Technique`, `ReviewStatus`, `GeneratedTest`, `LLMProvider`, `ReviewRequiredError`)
- [x] FastAPI skeleton: `/api/health` + all section 4.7 endpoints stubbed with HTTP 501
- [x] SUT stubs with final signatures, `errors.py`, `faults.py` (fault switchboard)
- [x] Example spec `specs/pricing.spec.yaml` (2 functions, full 18-rule decision table)
- [x] Platform tests, `docs/TDD_LOG.md`, CI skeleton, PR template, `CONTRIBUTING.md`
- [ ] Review by Trung → merge → tag `v0.1.0` → announce to the team
