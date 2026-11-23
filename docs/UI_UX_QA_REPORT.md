# QA evidence — 2026-11-23

Reference redesign follow-up: initial viewport tests detected file input overflow at 375px. Fixed by constraining the file input and wrapping its label. Added search/no-match/reset and original/edit comparison checks. Review screenshots include a selected test. See latest execution results in the delivery summary. Full visual-diff and WCAG conformance checks remain outstanding.

- After sidebar/accessibility increment: workbench + responsive suites — **14 passed in 11.59s**, including all 20 view/viewport combinations. Screenshots refreshed.

- Baseline command: `.venv/Scripts/python.exe -m pytest tests/platform tests/e2e_playwright/test_workbench.py -q` — **272 passed in 22.08s**.
- Initial responsive command: `.venv/Scripts/python.exe -m pytest tests/e2e_playwright/test_ui_responsive.py -q` — **4 passed in 4.98s**; five views each at four widths. Saved screenshots and asserted no page-level horizontal overflow.
- Existing workbench fixture checks JavaScript page errors. This does not check all browser console messages or every failed network request.
- Tests use temporary SQLite and mock LLM; real provider, deployed instance and production credentials are not covered.

Outstanding: visual-diff baselines, screenshot review at every viewport, full keyboard/ARIA and WCAG 2.2 AA contrast audit, empty database and error-state matrix, production API request audit, end-to-end real-provider approval/execution/export evidence, backup and rollback tests.

The local Python executable is available outside the sandbox; initial sandbox attempts failed due to inaccessible installation. Approved test execution succeeded. No production readiness claim is made.
