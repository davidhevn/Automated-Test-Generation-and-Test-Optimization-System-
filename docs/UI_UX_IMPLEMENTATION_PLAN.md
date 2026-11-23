# Incremental modernization plan

1. Baseline: inventory routes, API calls and seeded/empty/error states; capture original screenshots and freeze business tests. Initial inventory complete; original screenshots still needed.
2. Foundation: semantic tokens, visible keyboard focus, skip link, responsive navigation. First increment implemented; full contrast and keyboard audit pending.
3. Dashboard: explain metric provenance; show no-run state and real recent executions only when supported by APIs. Primary generation action implemented.
4. Generation: validate YAML using existing parser, add highlighted editor without replacing request payloads; explain EP/BVA/DT and AI approval prerequisites.
5. Review: searchable list/detail layout, original-versus-edited comparison and audit records using existing API contracts. Preserve approval and authorization checks.
6. Execution: default/advanced risk columns and score explanations. Render only states supported by actual execution responses.
7. Reports: no-run state, actual before/after metrics and explicit export failures. Preserve IEEE 829 outputs.
8. QA: complete seeded workflow, empty database, rejected AI, validation failures, network errors, keyboard, contrast and four viewports. Establish image baselines before enabling screenshot-diff gating.
9. Release: staging smoke test, durable storage and backup restore verification, production configuration/auth review, monitoring, rollback and approved deployment.

Do not change calculation engines or API contracts to match mockup data. Use the supplied blue/navy/light-background direction and existing sprite until an audited icon replacement is ready.
