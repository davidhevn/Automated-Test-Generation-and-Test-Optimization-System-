## Phase / Issue
<!-- Phase (1..9, 2A, 2B, 6A, 6B, 7A, 7B) and linked issue, e.g. "Phase 3 — closes #12" -->

## What changed
<!-- Short description. Keep PRs small (~400 lines when possible). -->

## Definition of Done checklist
- [ ] `ruff check .` reports 0 errors
- [ ] `pytest -m platform --cov=app --cov-branch` passes locally (coverage of `app/` >= 85%)
- [ ] Tests were written first (TDD) and cycles logged in `docs/TDD_LOG.md` (>= 4 per member)
- [ ] Contracts unchanged — or `docs/CONTRACTS.md` updated in this PR and coordinated with teammate
- [ ] No secrets committed (`.env`, API keys, `*.db`)
- [ ] Branch is rebased on latest `main`; CI is green
- [ ] Phase-specific DoD in `docs/PROJECT_PLAN.md` is satisfied

## How to verify
<!-- Commands or steps for the reviewer -->

## Reviewer
<!-- Hoang -> Trang | Trang -> Hoang -->
