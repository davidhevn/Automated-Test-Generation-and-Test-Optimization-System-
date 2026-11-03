# Contributing to AutoTestOpt

Team: **Nguyen Dai Hoang** (`DTC235210024`) · **Tran Thi Huyen Trang** (`DTC235340026`). Full plan: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).

## 1. Git workflow (Feature-Branch + Pull Request)
- `main` is always green. **No direct pushes to `main`.**
- Branches: `feat/<phase>-<short-name>` (e.g. `feat/p2a-sut-core-modules`, `feat/p3-combinatorial-engine`), `fix/p3-bva-off-by-one`, `docs/...`.
- Commits follow **Conventional Commits** with an issue reference:
  `feat(bva): implement 6-point boundary generator [#12]` — types: `feat fix test refactor docs ci chore`.
- Every PR requires peer review from the other team member (**Hoang ↔ Trang**) and a green CI; merge with **Squash and merge**.
- Baseline tags: `v0.1.0` (P1) · `v0.5.0` (P2–P4) · `v0.9.0` (P5–P7A) · `v1.0.0` (P7B–P9).
- Create one GitHub Issue per task, labelled `phase-N`, closed by the PR.

## 2. Environment and style
- Python **3.12**, virtualenv in `.venv` (Windows: `py -3.12 -m venv .venv` then `.venv\Scripts\activate`).
- `ruff check .` must report **0 errors** before opening a PR. Line length 100.
- Type hints on public functions; short English docstrings.
- Never commit `.env`, `*.db`, `htmlcov/`, `coverage.xml`, `.venv/`. API keys live only in `.env`.

## 3. Testing conventions
- Markers (applied automatically by folder in `tests/conftest.py`): `platform`, `unit`, `e2e`, `generated`.
- **TDD (Red → Green → Refactor)**: write the failing test first. Log >= 4 cycles per member in [docs/TDD_LOG.md](docs/TDD_LOG.md).
- Test names: `test_<component>_<behaviour>_<condition>`.
- Platform coverage target: >= 85% line coverage of `app/`.

## 4. Contracts
Interfaces between phases are frozen in [docs/CONTRACTS.md](docs/CONTRACTS.md). To change one: edit that file **in the same PR** and coordinate with your teammate.

## 5. Communication
Daily 10-minute sync in chat (yesterday / today / blockers). Blocked for more than 2 hours → message immediately. Update [docs/PROGRESS.md](docs/PROGRESS.md) at the end of each phase.
