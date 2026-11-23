# UI/UX audit — 2026-11-23

## Verified architecture

FastAPI serves a vanilla JavaScript SPA (`app/web/index.html`, `app.js`, `styles.css`). No React router or component framework. `showView` switches five sections and writes the URL hash. Charts use Chart.js from a CDN. Existing SVG sprite supplies icons. REST requests use `/api`; backend algorithms and exports remain outside the presentation layer.

## Inventory

Dashboard: coverage/APFD charts and accessible table alternatives. Generation: YAML input, upload, deterministic and AI generation, generated results. Review: queue, selection, source editor and line diff, review actions. Execution: strategy selector, priority table, run action. Reports: latest-run export links. Shared states include notifications, demo fallback, selected review item and last run.

## Confirmed findings

| Priority | Evidence | Finding / next action |
| --- | --- | --- |
| P1 | `app.js:call` falls back for network errors and 404/405/501 | Synthetic demo metrics can replace failed API responses. Separate explicit demo mode from production errors before go live. Banner exists but is insufficient assurance. |
| P1 | Existing focus CSS lacks a global visible indicator | Added focus-visible and skip-to-content in this increment. |
| P2 | `--muted: #898781` on light surfaces | Low contrast for small helper text; replaced with semantic muted token. Full WCAG audit pending. |
| P2 | Desktop screenshot and `.topbar` | Dense horizontal navigation; added desktop sidebar while preserving small-screen layout. |
| P2 | Dashboard screenshot | No primary generation entry point; added Create First Test Suite button. |
| P2 | Dashboard model and charts | Metrics describe module experiment results, not historical run trends. Do not manufacture run history or comparison deltas. |
| P2 | Existing tab markup | Full ARIA tab keyboard semantics require audit and arrow-key implementation. |
| P2 | Dark theme variables | Some component surfaces remain hard-coded white. Do not expose a dark toggle until all surfaces are verified. |

Viewport smoke evidence: screenshots for all five views at 375, 768, 1024 and 1440 under `screenshots/after/`. These cover default seeded state, not every populated, loading or error state. Page-level overflow assertions passed before the sidebar increment; rerun results are recorded separately.

Live reference could not be fetched by the web tool. Local browser tests are not proof of deployed behavior. Authentication, tenant isolation, persistence, backup/restore, resource limits and deployment smoke tests remain separate release gates.
