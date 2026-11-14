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

_(Cycle 1 — Phase 3 — is recorded on branch `feat/p3-combinatorial-engine`.)_

### Cycle 2 — Phase 5: Playwright workflow generator
| Step | What happened |
| :--- | :--- |
| 🔴 **RED** | Wrote `tests/platform/test_playwright_gen.py` (14 tests: the 3 workflows of `specs/workflows.yaml`, translation of every step type to Playwright calls, `repeat` unrolling with `{i}`, rejection of unknown steps / bad test ids / absolute URLs / empty workflows / broken YAML, string escaping, CLI). Collection failed with `ImportError: cannot import name 'WorkflowSpecError' from 'app.engine.playwright_gen'` — the module was a placeholder. |
| 🟢 **GREEN** | Implemented `parse_workflows`/`load_workflows` (validated step vocabulary), `generate_workflow_tests` (one `GeneratedTest` with `technique=UI` per workflow) and `write_workflow_file` + CLI. **14 passed**; the generated `tests/e2e_playwright/test_generated_workflows.py` runs green next to the hand-written Page Object tests: `pytest -m e2e` = 13 passed in ~5 s, 5 consecutive runs, 0 flaky (reference SUT). |
| 🔵 **REFACTOR** | Replaced the string-concatenated prefix selector with one escaped literal `[data-testid^="..."]`; excluded the generated E2E file from Ruff like `tests/generated_unit`. |

