# TDD Log (Red → Green → Refactor)

Evidence for report Table 12. One entry per observed cycle.
Team members: **Nguyen Dai Hoang** (`DTC235210024`) and **Tran Thi Huyen Trang** (`DTC235340026`).
Output quoted below was observed while developing Phase 1 (`pytest -m platform`).

## Phases 1 / 2A / 4 / 6A / 7A / 8 — Nguyen Dai Hoang

### Cycle 1 — Platform core (config, DB, interfaces, faults, API skeleton)
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | Wrote `test_config.py`, `test_interfaces.py`, `test_faults.py`, `test_db_roundtrip.py`, `test_health.py`, `test_api_stubs.py` first. Running `pytest tests/platform` stopped with `ImportError: cannot import name 'config' from 'app' (unknown location)` — no application code existed yet. |
| 🟢 **GREEN** | Created the `app` / `sut_orderbooker` packages, `config.py` (pydantic-settings), `db.py` (SQLAlchemy engine with WAL), `models/entities.py` (6 tables + schemas), `engine/interfaces.py`, `sut_orderbooker/faults.py`. The 31 tests for config / interfaces / faults / db passed on the first run. |
| 🔵 **REFACTOR** | Set `asyncio_default_fixture_loop_scope = "function"` in `pyproject.toml` to remove the pytest-asyncio deprecation warning; marked ORM classes `TestCase`/`TestRun`/`TestResult` with `__test__ = False` so pytest never collects them. |

### Cycle 2 — API skeleton, SUT stubs and example spec
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | `test_api_stubs.py` (11 contract endpoints must answer 501 and appear in OpenAPI), `test_sut_stubs.py` (signatures + shared error base class) and `test_spec_example.py` (18 unique decision rules that agree with an independent restatement of the discount rule) were written before `main.py`, the routers, the SUT stubs and `specs/pricing.spec.yaml` existed. |
| 🟢 **GREEN** | Implemented `create_app()` with `/api/health` and 4 stub routers (`not_implemented()` → HTTP 501), SUT stubs + `errors.py`, and generated the spec from the business rule. Full suite: **117 passed**, only the layout checks of the next cycle failed. |
| 🔵 **REFACTOR** | Moved the shared 501 behaviour into `app/api/_common.py` instead of repeating `HTTPException(...)` in every route. |

### Cycle 3 — Project layout and dependency pinning
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | `test_project_layout.py` required `docs/PROGRESS.md` and `docs/TDD_LOG.md`; a new test required every dependency to be pinned with `==`. Result: `4 failed, 42 passed` (2 missing docs, `requirements.txt` and `requirements-dev.txt` still used `>=`). |
| 🟢 **GREEN** | Pinned all dependencies to the versions verified in a clean `.venv`, added the two docs. |
| 🔵 **REFACTOR** | Layout/pinning checks are table-driven (`parametrize`) so adding a required file is a one-line change. |

### Cycle 4 — CI failure: bare ``pytest`` could not import the project
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | GitHub Actions failed on the PR with ``ModuleNotFoundError: No module named 'app'`` at ``tests/platform/conftest.py``. Reproduced locally with ``.venv\Scripts\pytest -m platform``: the console script does not put the repo root on ``sys.path`` (``python -m pytest`` does, which is why local runs and the earlier clean-clone check passed). Added ``test_pytest_console_script_can_import_project_packages``. |
| 🟢 **GREEN** | Added ``pythonpath = ["."]`` to ``[tool.pytest.ini_options]`` in ``pyproject.toml``. Bare ``pytest -m platform`` now passes: **122 passed**, coverage 100 %. |
| 🔵 **REFACTOR** | None needed; the regression test documents why the setting exists. |

> Trang: add your own cycles below (>= 4 cycles across Phases 3, 2B, 5, 6B, 7B).

## Phases 3 / 2B / 5 / 6B / 7B — Tran Thi Huyen Trang

### Cycle 1 — Phase 3: spec parser + EP / BVA / Decision Table generator
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | Wrote `tests/platform/test_spec_parser.py` (17 tests: loading, validation errors, identifier guard, AST extraction, spec ↔ source check) and `tests/platform/test_combinatorial_gen.py` (23 tests: 6-point BVA for int/float, one-sided `raises`, EP partitions, DT rules + missing/duplicate/conflict analysis, HITL guard of `write_pytest_file`, CLI, and an end-to-end run of the generated suite against a reference SUT). Running them stopped at collection with `ImportError: cannot import name 'CombinatorialTestGenerator' from 'app.engine.combinatorial_gen'` — both modules were still placeholders. |
| 🟢 **GREEN** | Implemented `spec_parser.py` (Pydantic models, `load_spec`/`parse_spec`, `extract_signatures`, `check_spec_against_source`) and `combinatorial_gen.py` (`CombinatorialTestGenerator`, `write_pytest_file`, CLI). Added `validate_subtotal` + `returns: {echo: ...}` to `specs/pricing.spec.yaml` and created `specs/inventory.spec.yaml`. Full platform suite: **162 passed**; the generated suite passes on a contract-correct reference SUT and the off-by-one fault (`max` 100 → 99) is caught by `TC-BVA-PRI-005` (qty = 100). |
| 🔵 **REFACTOR** | Replaced per-field `field_validator(lambda ...)` assignments with one reusable `Identifier = Annotated[str, AfterValidator(...)]` type (private `_name` attributes risked being treated as Pydantic private attributes); ran `ruff format`. Still 162 passed, coverage `combinatorial_gen.py` 96 %, `spec_parser.py` 89 %. |

### Cycle 2 — Phase 5: Playwright workflow generator
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | Wrote `tests/platform/test_playwright_gen.py` (14 tests: the 3 workflows of `specs/workflows.yaml`, translation of every step type to Playwright calls, `repeat` unrolling with `{i}`, rejection of unknown steps / bad test ids / absolute URLs / empty workflows / broken YAML, string escaping, CLI). Collection failed with `ImportError: cannot import name 'WorkflowSpecError' from 'app.engine.playwright_gen'` — the module was a placeholder. |
| 🟢 **GREEN** | Implemented `parse_workflows`/`load_workflows` (validated step vocabulary), `generate_workflow_tests` (one `GeneratedTest` with `technique=UI` per workflow) and `write_workflow_file` + CLI. **14 passed**; the generated `tests/e2e_playwright/test_generated_workflows.py` runs green next to the hand-written Page Object tests: `pytest -m e2e` = 13 passed in ~5 s, 5 consecutive runs, 0 flaky (reference SUT). |
| 🔵 **REFACTOR** | Replaced the string-concatenated prefix selector with one escaped literal `[data-testid^="..."]`; excluded the generated E2E file from Ruff like `tests/generated_unit`. |

### Cycle 3 — Phase 6B: Test Summary Report exporter
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | Wrote `tests/platform/test_report_exporter.py` (16 tests: schema validation incl. percentages > 100 and fault positions > n_tests, optional sections, before/after deltas, APFD step curve, exit-criteria evaluation, PNG charts, the 10 report sections in Markdown and HTML, HTML escaping of fault descriptions, CLI). Collection failed: `ImportError: cannot import name 'ReportDataError' from 'app.engine.report_exporter'`. |
| 🟢 **GREEN** | Implemented the Pydantic schema, `coverage_rows`, `apfd_curve`, `evaluate_exit_criteria`, Matplotlib charts, Markdown + self-contained HTML (Jinja2 autoescape, base64 charts) and the CLI. **16 passed**. |
| 🔵 **REFACTOR** | Rendered an example report and inspected the PNGs: the coverage legend covered the "90"/"91" bar labels, so it moved to a figure-level row above both panels. Tests still green. |

### Cycle 4 — Phase 7B: Workbench tab restored from the URL
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | `tests/e2e_playwright/test_workbench.py::test_workbench_tab_is_restored_from_url_hash` failed: after `page.goto(".../#review")` on an already open Workbench, `view-review` stayed hidden and the aria snapshot still showed the Dashboard tab selected (5 passed, 1 failed). Navigating to a new hash does not reload the page, and `app.js` only read the hash once at start-up. |
| 🟢 **GREEN** | Added a `hashchange` listener that calls the same `fromHash()` used at start-up. **6 passed**, 3 runs in a row. |
| 🔵 **REFACTOR** | Moved the list of valid views into one `VIEWS` constant shared by start-up and the listener. Screenshots then showed two cosmetic issues (metric toggle had no pressed style, status pills stretched in the queue) — fixed in CSS. |

