# CONTRACTS — Interfaces between phases

> **Frozen at Phase 1 (v0.1.0).** Source of truth for everything the two team members (Hoang & Trang) share. To change anything here, edit this file **in the same PR** and notify your teammate. Sections keep the numbering of `docs/PROJECT_PLAN.md` (section 4).

## 4. HỢP ĐỒNG GIAO TIẾP GIỮA CÁC PHASE (Contracts)

> Phần này là "nguồn sự thật" đã được đóng băng trong `docs/CONTRACTS.md` ở Phase 1.

### 4.1 Cấu trúc thư mục chuẩn

```
autotestopt-system/
├── app/
│   ├── main.py · config.py · db.py
│   ├── models/entities.py
│   ├── engine/
│   │   ├── interfaces.py          # dataclass + Protocol dùng chung (P1 - Hoàng)
│   │   ├── spec_parser.py         # P3 - Trang
│   │   ├── combinatorial_gen.py   # P3 - Trang
│   │   ├── ai_synthesizer.py      # P4 - Hoàng
│   │   ├── playwright_gen.py      # P5 - Trang
│   │   ├── git_churn.py           # P6A - Hoàng
│   │   ├── risk_prioritizer.py    # P6A - Hoàng
│   │   ├── coverage_analyzer.py   # P6A - Hoàng
│   │   └── report_exporter.py     # P6B - Trang
│   ├── api/ routes_spec.py · routes_generation.py · routes_review.py · routes_execution.py   # P7A - Hoàng
│   └── web/ index.html · app.js · styles.css                                                 # P7B - Trang
├── sut_orderbooker/               # P2A (Hoàng: 5 module + faults) & P2B (Trang: server + web_ui)
│   ├── pricing_engine.py · inventory_service.py · checkout_controller.py
│   ├── auth_service.py · refund_service.py · errors.py · faults.py · server.py · web_ui/
├── specs/ pricing.spec.yaml · inventory.spec.yaml · workflows.yaml
├── tests/ platform/ · baseline_manual/ · generated_unit/ · e2e_playwright/{pages/}
├── experiments/ run_experiment.py
├── docs/ PROJECT_PLAN.md · CONTRACTS.md · TDD_LOG.md · PROGRESS.md
├── .github/ workflows/autotestopt-ci.yml · PULL_REQUEST_TEMPLATE.md
└── Dockerfile · docker-compose.yml · pyproject.toml · requirements.txt · requirements-dev.txt · .env.example · README.md
```

### 4.2 Dataclass & interface dùng chung — `app/engine/interfaces.py` (Hoàng đã viết ở P1)

```python
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

class Technique(StrEnum):
    EP = "EP"; BVA = "BVA"; DT = "DT"; AI = "AI"; UI = "UI"

class ReviewStatus(StrEnum):
    NOT_REQUIRED = "NOT_REQUIRED"     # test sinh bằng thuật toán tất định (EP/BVA/DT)
    PENDING_REVIEW = "PENDING_REVIEW" # test do AI sinh, chờ người duyệt
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

@dataclass
class GeneratedTest:
    test_id: str                 # ví dụ "TC-BVA-001"
    technique: Technique
    target_module: str           # "pricing_engine"
    target_function: str         # "validate_quantity"
    inputs: dict[str, Any]
    expected: Any                # giá trị trả về, hoặc {"raises": "InvalidQuantityError"}
    description: str = ""
    code: str | None = None      # nguồn pytest (bắt buộc với technique=AI)
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED

class ReviewRequiredError(Exception):
    """Raised when an AI-generated test that is not APPROVED is about to be written/run."""

@runtime_checkable
class LLMProvider(Protocol):
    def generate_tests(self, prompt: str) -> str: ...   # trả về mã pytest dạng text
```

Hàm **ghi file pytest** dùng chung: `write_pytest_file(tests: list[GeneratedTest], out_path: str) -> str` (Trang viết ở P3; P4 tái sử dụng). **Ràng buộc cứng:** hàm này **từ chối** (raise `ReviewRequiredError`) mọi test có `technique=AI` mà `review_status != APPROVED`.

### 4.3 Định dạng Spec YAML — `specs/*.spec.yaml`

```yaml
module: pricing_engine
functions:
  - name: validate_quantity
    params:
      - {name: qty, type: int, min: 1, max: 100, step: 1}   # → EP + BVA
    raises: {exception: InvalidQuantityError, when: out_of_range}
  - name: calculate_discount
    params:
      - {name: tier,          type: enum, values: [STANDARD, SILVER, GOLD]}
      - {name: coupon,        type: enum, values: [NONE, WELCOME10, VIP20]}
      - {name: is_flash_sale, type: bool}
    decision_table:          # → Decision Table (18 rule 3×3×2)
      conditions: [tier, coupon, is_flash_sale]
      rules:
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: false}, expect: 0.20}
        # ... đủ 18 rule (3×3×2)
```

### 4.4 SUT OrderBooker — API công khai (Hoàng hiện thực ở P2A, Trang dùng ngay cho P3 & P2B)

| Module | Hàm / Lớp | Quy tắc nghiệp vụ |
| :--- | :--- | :--- |
| `pricing_engine` | `validate_quantity(qty:int)->int` | Hợp lệ 1…100, ngoài khoảng → `InvalidQuantityError` |
| | `validate_subtotal(subtotal:float)->float` | Hợp lệ 0.01…10000.00, ngoài khoảng → `InvalidSubtotalError` |
| | `calculate_discount(tier, coupon, is_flash_sale)->float` | `max(tier_rate, coupon_rate) + (0.15 nếu flash sale)`, **trần 0.30**. tier: STANDARD 0 / SILVER 0.05 / GOLD 0.10. coupon: NONE 0 / WELCOME10 0.10 / VIP20 0.20 (**chỉ GOLD**, tier khác → 0). Ví dụ: GOLD+VIP20, không flash = **0.20** |
| | `calculate_tax(amount:float)->float` | 8.25%, làm tròn 2 chữ số (half-up) |
| | `calculate_shipping(tier, subtotal)->float` | Phí 9.99; GOLD miễn phí khi `subtotal >= 100`; tier khác miễn phí khi `>= 200` |
| | `price_order(unit_price, qty, tier, coupon, is_flash_sale)->OrderPrice` | Dataclass: `subtotal, discount_rate, discount_amount, tax, shipping, total` |
| `inventory_service` | `InventoryService.reserve(sku, qty)`, `release(sku, qty)`, `restock(sku, qty)`, `stock_of(sku)` | Không cho tồn kho âm; reserve lỗi phải rollback |
| `checkout_controller` | `CheckoutController.checkout(cart, user, payment_gateway)->Order` | Giỏ rỗng → `EmptyCartError`; gateway timeout → rollback kho; chống thanh toán trùng |
| `auth_service` | `AuthService.login(email, password)`, `register(email, password)` | Khóa tài khoản **ở lần sai thứ 5**; email không phân biệt hoa/thường |
| `refund_service` | `RefundService.refund(order_id, amount, admin_id)` | Chỉ trong **30 ngày** (ngày 30 vẫn hợp lệ); refund ≤ số tiền đã trả; ghi audit log có `admin_id` |

> Nếu cần tinh chỉnh chi tiết, Hoàng phải cập nhật bảng này + `specs/*.yaml` + báo Trang trong cùng PR.

### 4.5 Fault injection — `sut_orderbooker/faults.py` (Hoàng đã tạo switchboard ở P1, gắn 20 lỗi ở P2A)
```python
def is_active(fault_id: str) -> bool:   # đọc env FAULTS="F01,F05,..." ; mặc định rỗng = bản đúng (golden)
```
Mỗi lỗi F-01…F-20 (bảng ở Phụ lục C của report) là **một nhánh `if faults.is_active("F01"):`** làm sai hành vi.

### 4.6 Bảng dữ liệu (SQLite) — `app/models/entities.py`
`RequirementSpec(id, name, format, content, created_at)` · `TestCase(id, spec_id, test_id, technique, target_module, target_function, code, expected_json, review_status, reviewer, reviewed_at)` · `TestRun(id, started_at, strategy, total, passed, failed)` · `TestResult(id, run_id, test_id, status, duration_ms)` · `DefectRecord(id, module, fault_id, severity, found_by_test)` · `CoverageReport(id, run_id, module, line_pct, branch_pct)`.

### 4.7 REST API (P7A) — tiền tố `/api`
| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| GET | `/health` | Kiểm tra sống |
| POST | `/specs` | Upload spec YAML/JSON |
| POST | `/generate/combinatorial` | Sinh EP/BVA/DT từ spec |
| POST | `/generate/ai` | Sinh test bằng LLM → trạng thái `PENDING_REVIEW` |
| GET | `/review/queue` | Danh sách test chờ duyệt |
| POST | `/review/{id}/approve` · `/reject` · `/edit` | Duyệt / từ chối / sửa code rồi duyệt |
| POST | `/execute` | Chạy suite (strategy: `risk` \| `greedy` \| `random` \| `original`) |
| GET | `/coverage/{run_id}` | Line/Branch % theo module |
| GET | `/report/{run_id}.html` · `.md` | Xuất Test Report |

---

### 4.8 Clarifications added in Phase 1 (implemented in code)

| Topic | Decision |
| :--- | :--- |
| Shared SUT errors | All SUT exceptions live in `sut_orderbooker/errors.py` and derive from `OrderBookerError`. Each SUT module re-exports the ones it raises: `pricing_engine` -> `InvalidQuantityError`, `InvalidSubtotalError`; `inventory_service` -> `OutOfStockError`; `checkout_controller` -> `EmptyCartError`; `auth_service` -> `AccountLockedError`, `InvalidCredentialsError`; `refund_service` -> `RefundNotAllowedError`. Generated tests reference errors by class name (`expected = {"raises": "InvalidQuantityError"}`) and import them from the module under test. |
| Fault API | `sut_orderbooker.faults` exposes `FAULT_IDS` (F01..F20), `active_faults()` and `is_active(id)`. IDs are normalised (`F-01`, `f01` and ` F01 ` are equal). Unknown IDs (e.g. `F99`) raise `ValueError` so typos fail loudly. The environment variable is read on every call, so tests can use `monkeypatch.setenv("FAULTS", "F01")`. |
| Stubs | Until Phase 2A every SUT function/method raises `NotImplementedError` with the exact signature of section 4.4. `OrderPrice`, `Cart`, `CartItem` and `Order` dataclasses are defined as contract types and may be **extended** (not renamed) by Phase 2A. |
| API stubs | Every endpoint of section 4.7 answers `501` with `detail` naming the implementing phase. Path parameters: `/review/{item_id}/...`, `/coverage/{run_id}`, `/report/{run_id}.html` and `.md`. |
| LLM provider | `LLMProvider` is `runtime_checkable`; implementations arrive in Phase 4. |
| Pytest markers | Applied automatically by folder in `tests/conftest.py`: `tests/platform` -> `platform`, `baseline_manual` -> `unit`, `generated_unit` -> `generated`, `e2e_playwright` -> `e2e`. `--strict-markers` is on. |
| Pytest collection | ORM classes `TestCase`/`TestRun`/`TestResult` set `__test__ = False` so pytest never tries to collect them. |


### 4.9 Phase 3 additions (spec format & generator) — Trang

Backward-compatible extensions; nothing in sections 4.1–4.8 is renamed or removed.

| Topic | Decision |
| :--- | :--- |
| Spec top level | Optional `package` (default `sut_orderbooker`). `functions` must contain at least one entry; function names are unique per class. |
| Param types | `int`, `float` (need `min`, `max`; `step` defaults to 1 / 0.01), `enum` (non-empty unique `values`), `bool`, `const` (fixed `value`, e.g. a SKU). |
| Identifiers | Package, module, function, class, exception, parameter and setup names must be Python identifiers — an uploaded spec can never inject code into a generated file. |
| `raises.when` | `out_of_range` (default), `below_min` or `above_max`. Points outside the range on a side that is not covered have no specified outcome and are **not generated**. |
| `returns` | Optional `{echo: <param>}`: the function returns that argument unchanged (e.g. `validate_quantity`). |
| Class targets | `class: InventoryService` + optional `setup: [{call: restock, args: {...}}]` — every test builds a fresh instance, runs the setup calls, then calls the method. |
| Decision table | Conditions must be `enum`/`bool`/`const` params; every rule sets exactly the conditions with in-domain values. The generator reports missing / duplicate / conflicting rules; conflicts raise `DecisionTableError`. |
| `GeneratedTest.expected` | `{"raises": "ErrorName"}`, `{"no_raise": true}`, or the return value (floats compared with `pytest.approx`). |
| Test IDs | `TC-<EP|BVA|DT>-<first 3 letters of module>-<nnn>`, numbered per technique and spec, e.g. `TC-BVA-PRI-005`, `TC-EP-INV-001`. |
| Writer | `write_pytest_file(tests, out_path, *, spec=None) -> str`. The optional keyword `spec` supplies class/setup for method targets; Phase 4 can keep calling it with two arguments. Unapproved AI tests → `ReviewRequiredError` and nothing is written. UI tests are rejected (they belong to `playwright_gen`). |
| Output file | `tests/generated_unit/test_<module>_ep_bva_dt.py`; CLI: `python -m app.engine.combinatorial_gen specs/*.spec.yaml --out tests/generated_unit/`. |
| `specs/inventory.spec.yaml` | `InventoryService.reserve` with 10 units of `SKU-1` in stock: qty 1..10 succeeds, qty > 10 raises `OutOfStockError`. **Hoang (2A): please confirm the SUT matches this.** |


### 4.10 Phase 2B additions (storefront ↔ SUT) — Trang · **needs confirmation by Hoang (2A)**

The storefront never calls SUT modules directly; it goes through `sut_orderbooker/shop.py`.
Everything 2B assumes about the not-yet-written 2A internals sits in **one function,
`shop.build_services()`**. If 2A chooses differently, only that function (and these rows) change.
`tests/platform/reference_sut.py` implements exactly these assumptions as a test double.

| # | Assumption about Phase 2A | Used by |
| :-: | :--- | :--- |
| A1 | `InventoryService()`, `AuthService()` take no constructor arguments | `build_services` |
| A2 | `CheckoutController(inventory=...)` — the controller reserves stock itself and releases it if the gateway fails | checkout, WF-02 |
| A3 | `checkout(cart, user, payment_gateway)`: `user` has `.email .tier .coupon .is_flash_sale` (`shop.WebUser`); the gateway has `charge(amount, idempotency_key) -> str` and may raise `TimeoutError` (`shop.FakePaymentGateway`); returns `Order(order_id, total, status="PAID")` | checkout |
| A4 | `RefundService(checkout=..., inventory=...)`: `refund(order_id, amount, admin_id)` looks the order up in the controller, enforces the 30-day window and amount ≤ paid, **restocks the items**, writes the audit log, marks the order `REFUNDED`; otherwise `RefundNotAllowedError` | WF-03 |
| A5 | `AuthService.login` raises `InvalidCredentialsError` for attempts 1–4 and `AccountLockedError` from the 5th consecutive failure on (also for the right password afterwards) | WF-01 |
| A6 | `price_order`: discount on the subtotal, tax (8.25 %) on `subtotal - discount`, shipping decided on the subtotal. Example GOLD + VIP20, 4 × 25.00 → 100.00 − 20.00 + 6.60 + 0.00 = **86.60** | cart page, baseline |

Cart pricing = `price_order(unit_price=<cart subtotal>, qty=1, tier, coupon, flash_sale)`.

**Seed data** (`shop.py`): accounts `standard@ / silver@ / gold@ / admin@orderbooker.test` with passwords `Standard#123`, `Silver#123`, `Gold#123`, `Admin#123`; products `SKU-1..SKU-5`, 150 units each.

**Test mode:** `ORDERBOOKER_TEST_MODE=1` enables `POST /test/reset` (fresh seed data, sessions cleared) and `POST /test/flash-sale` (`enabled=true|false`).

**`data-testid` selectors** (used by `tests/e2e_playwright/pages/`):
`login-email`, `login-password`, `login-submit`, `login-error`, `account-locked-banner` ·
`nav-products`, `nav-cart`, `cart-count`, `nav-admin`, `nav-user`, `logout-button`, `page-error` ·
`search-input`, `search-button`, `no-results`, `product-card-<sku>`, `product-name-<sku>`, `product-price-<sku>`, `product-stock-<sku>`, `qty-input-<sku>`, `add-to-cart-<sku>` ·
`cart-empty`, `cart-line-<sku>`, `cart-qty-<sku>`, `remove-<sku>`, `coupon-input`, `apply-coupon`, `applied-coupon`, `price-subtotal`, `price-discount`, `price-tax`, `price-shipping`, `price-total`, `checkout-button` ·
`place-order`, `order-confirmation`, `order-id`, `order-status`, `order-total`, `continue-shopping` ·
`admin-notice`, `no-orders`, `order-row-<id>`, `order-total-<id>`, `order-status-<id>`, `refund-button-<id>`, `stock-<sku>`.

### 4.11 Phase 5 additions (E2E) — Trang

| Topic | Decision |
| :--- | :--- |
| Run | `pytest -m e2e` starts `sut_orderbooker.server:app` on a free port with `ORDERBOOKER_TEST_MODE=1` and calls `POST /test/reset` before every test. `E2E_BASE_URL` targets a running server; `HEADED=1` / `SLOWMO=300` for demos. |
| Pre-2A smoke mode | `E2E_APP=tests.e2e_playwright.reference_app:app pytest -m e2e` runs the same tests on the reference SUT. Remove from CI once 2A is merged. |
| Workflow spec | `specs/workflows.yaml`, step vocabulary documented in `app/engine/playwright_gen.py`; output `tests/e2e_playwright/test_generated_workflows.py`; test ids `TC-UI-WF01..03` (`Technique.UI`). |


### 4.12 Phase 6B — `experiments/results.json` schema (proposal by Trang, **Hoang (6A) please confirm**)

`app/engine/report_exporter.py` reads this file; only `coverage` is mandatory. A complete example
with **made-up numbers** is `experiments/results.example.json` (never quote it in the report).

```jsonc
{
  "meta": {"title": "...", "sut": "OrderBooker", "sut_version": "1.0.0",
           "generated_at": "ISO-8601", "commit": "short sha"},
  "coverage": {                       // percentages 0..100, from coverage.xml
    "before": {"label": "Baseline manual (18 tests)",
               "modules": {"pricing_engine": {"line": 55.0, "branch": 40.0}, "...": {}},
               "total": {"line": 57.5, "branch": 45.0}},
    "after":  {"label": "Optimized suite", "modules": {}, "total": {"line": 95.0, "branch": 91.5}}
  },
  "execution": {"total": 140, "passed": 140, "failed": 0, "skipped": 0, "duration_s": 14.2,
                "by_technique": {"MANUAL": 18, "EP": 14, "BVA": 17, "DT": 18, "AI": 26, "UI": 13}},
  "prioritization": {"n_tests": 140, "n_faults": 20,
                     "first_fault_positions": {"risk": [1, 3, ...], "random": [], "greedy": [], "original": []},
                     "apfd": {"risk": 0.80, "random": 0.52, "greedy": 0.69, "original": 0.41}},
  "faults": [{"id": "F01", "module": "pricing_engine", "description": "...", "severity": "high",
              "detected": true, "detected_by": "TC-BVA-PRI-005"}]
}
```

`first_fault_positions[s]` = 1-based position in strategy `s` of the first test that detects each
detected fault (APFD curve). APFD values are computed by 6A (`risk_prioritizer.compute_apfd`); the
exporter only displays them. Output: `experiments/reports/test_report.{md,html}` +
`experiments/reports/figures/{coverage_before_after,apfd_curves}.png`. Report sections follow the
IEEE 829 / ISO 29119-3 Test Summary Report; adapt `SECTIONS` when the course template is published.
Exit criteria: line ≥ 80 %, branch ≥ 70 %, APFD(risk) > APFD(random), all faults detected, 0 failures.


### 4.13 Phase 7B — API shapes the Workbench expects (proposal by Trang, **Hoang (7A) please confirm**)

`app/web/app.js` calls these endpoints; while one answers 404/405/501 the page shows labelled demo
data (yellow banner). Field names below are what the UI reads.

| Call | Request body | Response the UI reads |
| :--- | :--- | :--- |
| `GET /api/dashboard` *(new)* | – | `{kpis: {total_tests, faults_detected, faults_total, pending_reviews}, coverage, prioritization}` — `coverage`/`prioritization` exactly as in `results.json` (4.12) |
| `POST /api/specs` | `{name, format: "yaml", content}` | `RequirementSpecRead` (`id` used next) |
| `POST /api/generate/combinatorial` | `{spec_id}` | `{tests: [{test_id, technique, target_function, inputs, expected}]}` |
| `POST /api/generate/ai` | `{spec_id}` | `{queued: <n>}` |
| `GET /api/review/queue` | – | `[TestCaseRead]` (`id, test_id, target_module, target_function, code, review_status`; optional `original_code` for the diff) |
| `POST /api/review/{id}/approve` | `{reviewer}` | updated `TestCaseRead` |
| `POST /api/review/{id}/edit` | `{reviewer, code}` | updated `TestCaseRead` (status `APPROVED`) |
| `POST /api/review/{id}/reject` | `{reviewer, reason}` | updated `TestCaseRead` (status `REJECTED`) |
| `POST /api/execute` | `{strategy}` | `{run_id, strategy, total, passed, failed, order: [{rank, test_id, risk, D, C, F, U, status, duration_ms}]}` |
| `GET /api/report/{run_id}.html` / `.md` | – | opened in a new tab |

Errors: any other non-2xx answer shows `detail` in a toast. Charts use Chart.js 4.4.1 from jsDelivr;
offline, every chart still has a "Show as table" view.
