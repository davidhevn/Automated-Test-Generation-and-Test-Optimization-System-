# AutoTestOpt Comprehensive Test Summary & TCP Report — Run #1 (risk)

## 1. Report Identifier

| Item | Value |
| --- | --- |
| System under test | OrderBooker 1.0.0 |
| Generated at | 2026-11-23 09:17:15 |
| Commit | 65085b9 |
| Produced by | AutoTestOpt report_exporter |

## 2. Summary

Optimization raised total line coverage from 50.0% to 95.7% (+45.7 pts) and branch coverage from 32.8% to 90.6% (+57.8 pts). 5 of 5 exit criteria are met. The best prioritization strategy is 'risk' (APFD 0.670).

## 3. Test Items and Environment

- **Before:** Baseline manual (18 tests)
- **After:** Optimized suite (Combinatorial + AI + E2E)
- **Tools:** pytest, coverage.py (line + branch), Playwright (Chromium), GitHub Actions

## 4. Test Execution Results

| Total | Passed | Failed | Skipped | Duration (s) |
| --- | --- | --- | --- | --- |
| 11 | 11 | 0 | 0 | 0.2 |

Test cases by design technique:

| Technique | Tests |
| --- | --- |
| MANUAL | 18 |
| EP | 12 |
| BVA | 12 |
| DT | 18 |
| AI | 26 |
| UI | 19 |

## 5. Code Coverage (Before vs After Optimization)

| Module | Line before | Line after | Δ line | Branch before | Branch after | Δ branch |
| --- | --- | --- | --- | --- | --- | --- |
| pricing_engine | 52.0 | 95.2 | +43.2 | 38.0 | 90.0 | +52.0 |
| inventory_service | 48.0 | 96.8 | +48.8 | 30.0 | 91.7 | +61.7 |
| checkout_controller | 55.0 | 94.3 | +39.3 | 36.0 | 90.0 | +54.0 |
| auth_service | 50.0 | 97.9 | +47.9 | 32.0 | 93.8 | +61.8 |
| refund_service | 45.0 | 94.4 | +49.4 | 28.0 | 87.5 | +59.5 |
| TOTAL | 50.0 | 95.7 | +45.7 | 32.8 | 90.6 | +57.8 |

![Coverage before vs after](figures/coverage_before_after.png)

## 6. Test Prioritization (APFD)

| Strategy | APFD | Faults detected |
| --- | --- | --- |
| risk | 0.670 | 20/20 |
| greedy | 0.670 | 20/20 |
| random | 0.538 | 20/20 |
| original | 0.670 | 20/20 |

Suite size: 105 tests, 20 seeded faults.

![APFD curves](figures/apfd_curves.png)

## 7. Defects (Seeded Faults)

Detected 20 of 20 seeded faults.

| ID | Module | Severity | Description | Detected | Detected by |
| --- | --- | --- | --- | --- | --- |
| F01 | pricing_engine | high | Qty boundary | yes | TC-BVA-PRI-005 |
| F02 | pricing_engine | critical | Qty 0 order | yes | TC-BVA-PRI-001 |
| F03 | pricing_engine | critical | Discount cap | yes | TC-DT-PRI-018 |
| F04 | pricing_engine | medium | Tax float | yes | TC-AI-04 |
| F05 | pricing_engine | high | VIP20 coupon | yes | TC-AI-20 |
| F06 | inventory_service | critical | Negative stock | yes | TC-AI-06 |
| F07 | checkout_controller | critical | Timeout rollback | yes | TC-AI-13 |
| F08 | inventory_service | high | Webhook dup | yes | TC-AI-08 |
| F09 | inventory_service | medium | SKU KeyError | yes | TC-AI-21 |
| F10 | checkout_controller | high | Gold shipping | yes | TC-AI-18 |
| F11 | checkout_controller | critical | Empty cart | yes | TC-AI-12 |
| F12 | checkout_controller | critical | Double click | yes | TC-UI-WF02 |
| F13 | checkout_controller | medium | Currency overflow | yes | TC-EP-PRI-012 |
| F14 | auth_service | high | Lockout limit | yes | TC-UI-WF01 |
| F15 | auth_service | critical | JWT reset | yes | TC-AI-11 |
| F16 | auth_service | medium | Case duplicate | yes | TC-AI-09 |
| F17 | refund_service | high | Refund limit | yes | TC-AI-16 |
| F18 | refund_service | high | Refund restock | yes | TC-UI-WF03 |
| F19 | refund_service | low | Audit admin | yes | TC-AI-15 |
| F20 | refund_service | medium | 30-day limit | yes | TC-AI-15 |

## 8. Exit Criteria Evaluation

| Criterion | Target | Actual | Result |
| --- | --- | --- | --- |
| Line coverage >= 80% | >= 80% | 95.7% | MET |
| Branch coverage >= 70% | >= 70% | 90.6% | MET |
| APFD(risk) > APFD(random) | > 0.538 | 0.670 | MET |
| All seeded faults detected | 20/20 | 20/20 | MET |
| No failing tests on the golden SUT | 0 failed | 0 failed | MET |

## 9. Conclusion

Optimization raised total line coverage from 50.0% to 95.7% (+45.7 pts) and branch coverage from 32.8% to 90.6% (+57.8 pts). 5 of 5 exit criteria are met. The best prioritization strategy is 'risk' (APFD 0.670).

## 10. Approvals

| Role | Name | Signature / Date |
| --- | --- | --- |
| Test lead |  |  |
| Reviewer |  |  |
| Instructor |  |  |
