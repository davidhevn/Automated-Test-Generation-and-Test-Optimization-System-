# KẾ HOẠCH TRIỂN KHAI DỰ ÁN AutoTestOpt — GROUP 5 / TOPIC 5 (CẬP NHẬT 2 THÀNH VIÊN)

**Đề tài:** Automated Test Generation and Test Optimization System
**Môn:** Software Engineering — GV: PhD. Nguyen Thanh Hai (ICTU)
**Tài liệu tham chiếu bắt buộc:** `Group5_Topic5_Final_Project_Report.docx` (Chương 2–6) và `1_Project_Requirements.docx` (mục Topic 5)

| Thành viên | MSSV | Vai trò chính & Các Phase phụ trách |
| :--- | :--- | :--- |
| **Nguyen Dai Hoang** | DTC235210024 | **Tech Lead / Platform, SUT Core, AI-HITL, Risk TCP & DevOps** (Phase 1, 2A, 4, 6A, 7A, 8) |
| **Tran Thi Huyen Trang** | DTC235340026 | **Test Generation, SUT Web/Baseline QA, Playwright E2E & Web Workbench** (Phase 3, 2B, 5, 6B, 7B) |

> **Quy tắc vàng:** Không ai code "ngoài hợp đồng". Mọi giao tiếp giữa các phase (cấu trúc thư mục, signature hàm SUT, schema spec YAML, dataclass, REST API) đã được chốt ở **Mục 4** và đã được Hoàng đóng băng trong **Phase 1 (`docs/CONTRACTS.md`)**. Muốn đổi hợp đồng → hai thành viên thống nhất + sửa `docs/CONTRACTS.md` trong cùng 1 PR.

---

## 1. Mục tiêu sản phẩm (tóm tắt từ yêu cầu Topic 5)

1. Áp dụng ≥ 3 kỹ thuật thiết kế test: **EP, BVA (6 điểm), Decision Table**.
2. Sinh unit test tự động (`pytest`) từ đặc tả **và/hoặc AI**, **bắt buộc có bước người duyệt (HITL)** trước khi test được chạy.
3. Test UI tự động (**Playwright**) cho **≥ 3 workflow**: WF-01 Login + khóa tài khoản, WF-02 Giỏ hàng + coupon + checkout, WF-03 Admin refund + restock.
4. **Ưu tiên thứ tự chạy test** theo lịch sử lỗi + thay đổi mã nguồn (Git churn); đo bằng **APFD**.
5. Đo **Line & Branch coverage**, xuất **Test Report** + biểu đồ coverage **trước/sau** tối ưu.
6. Hệ thống đích (SUT): **OrderBooker** (e-commerce mini) có **20 lỗi cài sẵn (F-01 … F-20)** để đánh giá khả năng phát hiện lỗi.

---

## 2. Bảng phân công tổng thể & Lộ trình (Roadmap 2 thành viên)

Do nhóm hiện có **2 thành viên (Hoàng & Trang)**, toàn bộ khối lượng công việc được chia đều **50% – 50%** theo ranh giới kiến trúc rõ ràng, và **review chéo 1-1** (`Hoang ↔ Trang`):

| Phase | Tên gói công việc | Owner | Reviewer (duyệt PR) | Độ lớn | Phụ thuộc |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **1** | Khung dự án, hạ tầng, DB, hợp đồng giao tiếp (`CONTRACTS.md`) & CI cơ bản | **Hoàng** | Trang | S | — *(Đã xong ✅)* |
| **2A** | SUT OrderBooker Core (5 module nghiệp vụ Python) + 20 lỗi cài sẵn (`F-01..F-20`) | **Hoàng** | Trang | M | P1 |
| **3** | Spec Parser (`YAML` + `AST`) + Engine sinh test hộp đen EP / 6-point BVA / Decision Table | **Trang** | Hoàng | M | P1 |
| **4** | AI Synthesizer (`MockProvider` + `GeminiProvider`) + AST Guard + HITL Review Service | **Hoàng** | Trang | M | P1 |
| **2B** | SUT Web Storefront (`server.py` + `web_ui/` gắn `data-testid`) + 18 test cơ sở (`baseline_manual`) | **Trang** | Hoàng | M | P2A |
| **5** | Playwright E2E (3 workflow: Login, Cart/Coupon/Checkout, Admin Refund) + `playwright_gen.py` | **Trang** | Hoàng | M | P2B |
| **6A** | Risk-based TCP (`git_churn.py`, `risk_prioritizer.py`) + `coverage_analyzer.py` + `run_experiment.py` (APFD) | **Hoàng** | Trang | M | P2A, P3, P4 |
| **6B** | Bộ xuất báo cáo HTML/Markdown & vẽ biểu đồ Coverage / APFD (`report_exporter.py`) | **Trang** | Hoàng | S | P6A |
| **7A** | Backend FastAPI REST API + WebSocket tiến độ chạy test thời gian thực | **Hoàng** | Trang | M | P3, P4, P6A |
| **7B** | Giao diện Web Workbench SPA (`app/web/`: Dashboard, Spec Upload, HITL Diff Editor, Chart.js) | **Trang** | Hoàng | M | P7A (dùng mock trước) |
| **8** | Mở rộng CI/CD GitHub Actions, `Dockerfile`, `docker-compose.yml`, đóng gói `v1.0.0` | **Hoàng** | Trang | S | Tất cả |
| **9** | Đo số liệu thực nghiệm thật & cập nhật Báo cáo `.docx` + Slide thuyết trình | **Hoàng & Trang** | Chéo | M | Tất cả |

**Tổng hợp khối lượng:**
- **Hoàng:** P1 *(xong)* + P2A + P4 + P6A + P7A + P8 (+ 1/2 P9).
- **Trang:** P3 + P2B + P5 + P6B + P7B (+ 1/2 P9).

### Lộ trình thực hiện theo ngày (Roadmap 16 ngày)

| Ngày | Hoàng (Tech Lead / Backend / SUT Core / AI / TCP) | Trang (Test Gen / SUT Web / Playwright / Workbench UI) |
| :---: | :--- | :--- |
| **1–2** | ✅ **PHASE 1** (Đã hoàn thành trên nhánh `feat/p1-project-foundation`, 122 tests pass, CI xanh) | Review PR #1 của Phase 1, clone repo về máy, chạy thử `pytest -m platform` và đọc `docs/CONTRACTS.md` |
| **3–5** | **PHASE 2A:** Code 5 module Python của `sut_orderbooker` + gắn đủ 20 lỗi `F-01..F-20` | **PHASE 3:** Code `spec_parser.py` + `combinatorial_gen.py` (EP, 6-point BVA, Decision Table) + `write_pytest_file` |
| **6–7** | **PHASE 4:** Code `ai_synthesizer.py` (`MockProvider` + `GeminiProvider`, AST Guard, HITL Service) | **PHASE 2B:** Dựng `sut_orderbooker/server.py` + `web_ui/` (5 trang có `data-testid`) + viết 18 test `baseline_manual` |
| **8–10** | **PHASE 6A:** Code `git_churn.py`, `risk_prioritizer.py` (công thức $R(t)$ & APFD), `coverage_analyzer.py`, `run_experiment.py` | **PHASE 5:** Code Page Objects + 3 workflow Playwright (`WF-01..03`) + `playwright_gen.py` từ `specs/workflows.yaml` |
| **11–12** | **PHASE 7A:** Nối toàn bộ REST API (`app/api/routes_*.py`) + WebSocket tiến độ thực thi | **PHASE 6B:** Code `report_exporter.py` (xuất HTML/Markdown report + vẽ biểu đồ Matplotlib Figure 9) |
| **13–14** | **PHASE 8:** Mở rộng `.github/workflows/autotestopt-ci.yml`, viết `Dockerfile` + `docker-compose.yml` | **PHASE 7B:** Dựng giao diện Web Workbench (`app/web/index.html`, `app.js`, `styles.css` + Chart.js + HITL Diff Editor) |
| **15–16** | **PHASE 9:** Tích hợp end-to-end, chạy `run_experiment.py`, cập nhật Ch.3, 4, 6, Appendix B, C & Slide | **PHASE 9:** Kiểm thử E2E trên UI Workbench, cập nhật Ch.1, 2, 5, 7, Appendix A, D & Slide |

> **Mốc đồng bộ quan trọng:**
> - **Cuối Ngày 2:** Merge PR #1 vào `main` và gắn tag `v0.1.0`.
> - **Cuối Ngày 7:** Hoàn thành P2A, P2B, P3, P4 → gắn tag `v0.5.0`.
> - **Cuối Ngày 12:** Hoàn thành P5, P6A, P6B, P7A → gắn tag `v0.9.0`.
> - **Cuối Ngày 16:** Hoàn thành P7B, P8, P9 → gắn tag `v1.0.0`.

---

## 3. Quy ước làm việc chung (BẮT BUỘC)

### 3.1 Git workflow (Feature-Branch + Pull Request — Topic 4)
- Nhánh `main` luôn **xanh** (CI pass). **Cấm push trực tiếp lên `main`.**
- Đặt tên nhánh: `feat/<phase>-<mô-tả-ngắn>`, ví dụ `feat/p2a-sut-core-modules`, `feat/p3-combinatorial-engine`.
- **Commit theo Conventional Commits** + gắn issue: `feat(bva): implement 6-point boundary generator [#12]`
  Loại: `feat`, `fix`, `test`, `refactor`, `docs`, `ci`, `chore`.
- Mỗi PR: ≤ ~400 dòng thay đổi nếu có thể; có mô tả, checklist DoD của phase; **thành viên còn lại review duyệt** (`Hoang ↔ Trang`) và CI xanh mới được merge (Squash and merge).
- Tag baseline: `v0.1.0` (sau P1) · `v0.5.0` (sau P2–P4) · `v0.9.0` (sau P5–P7A) · `v1.0.0` (sau P7B–P9).
- Mỗi người **tự tạo GitHub Issue** cho từng đầu việc trong phase của mình (label `phase-N`) và đóng bằng PR.

### 3.2 Môi trường & code style
- **Python 3.12**, virtualenv `.venv` tại gốc repo. Windows: `py -3.12 -m venv .venv` rồi `.venv\Scripts\activate`.
- Lint/format: **`ruff check .`** phải **0 lỗi** trước khi mở PR (cấu hình trong `pyproject.toml`).
- Type hints bắt buộc cho hàm public; docstring tiếng Anh ngắn gọn (báo cáo viết tiếng Anh).
- Không commit: `.env`, `*.db`, `htmlcov/`, `coverage.xml`, `.venv/`, `__pycache__/`.
- API key (Gemini) **chỉ** để trong `.env` (đã `.gitignore`).

### 3.3 Quy ước test
- Marker pytest: `@pytest.mark.platform` (test của AutoTestOpt), `unit` (test SUT), `e2e` (Playwright), `generated` (test do tool sinh ra).
- Quy tắc **TDD (Red → Green → Refactor)**: viết test lỗi trước, rồi mới code. Mỗi người **ghi lại ≥ 4 chu kỳ TDD** (test name, thay đổi code, refactor) vào `docs/TDD_LOG.md` — dùng làm bằng chứng cho báo cáo Bảng 12.
- Tên test: `test_<thành_phần>_<hành_vi>_<điều_kiện>`.
- Coverage nội bộ của platform (`app/`) mục tiêu ≥ 85% line.

### 3.4 Họp & giao tiếp
- Daily sync 10 phút giữa Hoàng & Trang: *Hôm qua làm gì – Hôm nay làm gì – Vướng gì*.
- Cuối mỗi phase: demo 5 phút + cập nhật `docs/PROGRESS.md` (✅/🔄/⛔).
- Vướng quá 2 giờ → nhắn trao đổi ngay để cùng gỡ.

---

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

## 5. CHI TIẾT TỪNG PHASE (CHO 2 THÀNH VIÊN: HOÀNG & TRANG)

---

### PHASE 1 — Khung dự án, hạ tầng & hợp đồng giao tiếp ✅ (ĐÃ XONG)
**Owner:** Hoàng · **Reviewer:** Trang · **Thời gian:** Ngày 1–2 · **Nhánh:** `feat/p1-project-foundation`

- [x] Khởi tạo repo GitHub `davidhevn/Automated-Test-Generation-and-Test-Optimization-System-`, cấu hình `.gitignore`, `.gitattributes`.
- [x] Tạo đầy đủ cây thư mục, `pyproject.toml`, `requirements.txt`, `requirements-dev.txt` (ghim `==`), `.env.example`.
- [x] Hiện thực `app/config.py`, `app/db.py` (SQLite WAL), `app/models/entities.py` (6 bảng ORM + Pydantic schemas), `app/engine/interfaces.py`, `app/main.py` + 4 router trả 501.
- [x] Tạo stub cho 5 module `sut_orderbooker/`, `errors.py`, `faults.py` và `specs/pricing.spec.yaml` (đủ 18 rule Decision Table).
- [x] Viết 122 platform tests đạt **100% Line & Branch Coverage** trên `app/`, `ruff check .` = 0 lỗi, CI GitHub Actions xanh.
- [ ] **Việc bàn giao cuối Phase 1:** Trang review PR #1 → merge vào `main` → gắn tag `v0.1.0`.

**Lệnh kiểm tra nhanh cho Trang khi clone về máy (Windows PowerShell):**
```powershell
git clone https://github.com/davidhevn/Automated-Test-Generation-and-Test-Optimization-System-.git
cd Automated-Test-Generation-and-Test-Optimization-System-
py -3.12 -m venv .venv ; .venv\Scripts\activate
pip install -r requirements-dev.txt ; playwright install chromium
copy .env.example .env
ruff check . ; pytest -m platform --cov=app --cov-branch
uvicorn app.main:app --reload     # mở http://127.0.0.1:8000/api/health và /docs
```

---

### PHASE 2A — SUT OrderBooker Core (5 Module Nghiệp Vụ + 20 Seeded Faults)
**Owner:** Hoàng · **Reviewer:** Trang · **Ngày 3–5** · **Nhánh:** `feat/p2a-sut-core-modules`

**Mục tiêu:** Hiện thực đầy đủ 5 module nghiệp vụ của hệ thống đích OrderBooker (bản golden đúng 100%) và gắn công tắc cho 20 lỗi cài sẵn `F-01..F-20`.

**Nhiệm vụ:**
- [ ] 2A.1 Hiện thực `pricing_engine.py` theo Mục 4.4 (golden, không lỗi).
- [ ] 2A.2 `inventory_service.py` (kho in-memory + khóa luồng `threading.Lock`; reserve/release/restock; rollback).
- [ ] 2A.3 `auth_service.py` (băm mật khẩu `hashlib`/`secrets`, đếm đăng nhập sai, khóa ở lần 5, session token).
- [ ] 2A.4 `checkout_controller.py` (giỏ → đơn hàng, gọi `PaymentGateway` giả lập có thể timeout, chống thanh toán trùng bằng idempotency key).
- [ ] 2A.5 `refund_service.py` (cửa sổ 30 ngày, refund ≤ đã trả, audit log có `admin_id`).
- [ ] 2A.6 **Fault injection (`F-01..F-20`)**: gắn đủ 20 lỗi theo bảng Appendix C của report (mỗi lỗi bọc bằng `if faults.is_active("Fxx"):`). Viết `tests/platform/test_faults_registry.py` chứng minh mỗi fault làm thay đổi đúng hành vi mục tiêu.

**DoD:** Bản golden chạy đúng toàn bộ quy tắc Mục 4.4; 20 fault đều kích hoạt độc lập qua biến môi trường `FAULTS`; `ruff check .` = 0 lỗi.

---

### PHASE 3 — Engine Sinh Test EP / BVA / Decision Table + Spec Parser
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 3–5** · **Nhánh:** `feat/p3-combinatorial-engine`

**Mục tiêu:** Từ spec YAML tự sinh test case hộp đen (EP, 6-point BVA, Decision Table) + ghi thành file pytest chạy được trên SUT.

**Nhiệm vụ:**
- [ ] 3.1 `spec_parser.py`: `load_spec(path)->ModuleSpec` (validate bằng Pydantic: thiếu `min/max`, enum rỗng… → báo lỗi rõ ràng); `extract_signatures(py_file)->list[FunctionSignature]` bằng `ast`.
- [ ] 3.2 `combinatorial_gen.py` — `CombinatorialTestGenerator`:
  - **EP:** 3 phân vùng/tham số số (dưới min, hợp lệ, trên max) + mỗi giá trị enum.
  - **BVA 6 điểm:** `min-step, min, min+step, max-step, max, max+step`.
  - **Decision Table:** tích Descartes các điều kiện, lấy `expect` từ rule trong spec; phát hiện rule thiếu/trùng/mâu thuẫn.
  - Trả `list[GeneratedTest]` (Mục 4.2).
- [ ] 3.3 `write_pytest_file(tests, out_path)` → sinh file `tests/generated_unit/test_<module>_ep_bva_dt.py` dùng `@pytest.mark.parametrize`; **từ chối test AI chưa APPROVED** (`ReviewRequiredError`).
- [ ] 3.4 CLI nhỏ: `py -m app.engine.combinatorial_gen specs/pricing.spec.yaml --out tests/generated_unit/`.
- [ ] 3.5 Viết ≥ 20 test platform cho parser + generator; ghi ≥ 2 chu kỳ TDD vào `docs/TDD_LOG.md`.

**DoD:** Sinh ≥ 40 test từ `pricing.spec.yaml` + `inventory.spec.yaml`; chạy pass 100% trên golden SUT và bắt được lỗi khi bật `F-01`, `F-02`, `F-03`; coverage engine ≥ 85%; ruff sạch.

---

### PHASE 4 — AI Synthesizer + AST Guard + HITL Review Service
**Owner:** Hoàng · **Reviewer:** Trang · **Ngày 6–7** · **Nhánh:** `feat/p4-ai-synthesizer-hitl`

**Mục tiêu:** Sinh unit test bằng LLM an toàn, có kiểm tra AST tự động + **bắt buộc người duyệt (HITL)**; chạy được **offline** qua `MockProvider`.

**Nhiệm vụ:**
- [ ] 4.1 Hiện thực `LLMProvider`: `MockProvider` (mặc định, sinh parametrize tất định theo AST, không cần mạng) và `GeminiProvider` (`google-genai`, `gemini-2.5-flash`).
- [ ] 4.2 Prompt builder từ AST/docstring/branch predicates của hàm SUT.
- [ ] 4.3 `AITestSynthesizer.validate_and_stage_candidate()`: kiểm tra `ast.parse`, bắt buộc có `assert`/`pytest.raises`, chặn import nguy hiểm (`os.system`, `subprocess`, `eval`, `exec`, `socket`…), đặt `review_status = PENDING_REVIEW`.
- [ ] 4.4 **HITL service:** lưu `TestCase` vào DB; `approve(id, reviewer)`, `reject(id, reason)`, `edit(id, new_code, reviewer)`. Chỉ `APPROVED` mới được ghi ra `tests/generated_unit/test_<module>_ai_hitl.py`.
- [ ] 4.5 Viết ≥ 15 test platform kiểm chứng guard AST và ràng buộc HITL; sinh thử ≥ 26 test AI cho `inventory_service`/`checkout_controller` và lưu thống kê vào `experiments/ai_synthesis_stats.json`.

**DoD:** Luồng generate → PENDING_REVIEW → approve → ghi file → pytest chạy xanh hoạt động offline; test AI chưa duyệt bị chặn tuyệt đối; ruff sạch.

---

### PHASE 2B — SUT Web Storefront + 18 Baseline Manual Tests
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 6–7** · **Nhánh:** `feat/p2b-sut-web-and-baseline`

**Mục tiêu:** Dựng giao diện web mini cho OrderBooker để phục vụ Playwright E2E và bộ 18 test thủ công làm mốc đo coverage "trước tối ưu".

**Nhiệm vụ:**
- [ ] 2B.1 Hiện thực `sut_orderbooker/server.py` + `sut_orderbooker/web_ui/` (FastAPI + Jinja2): 5 trang `/login`, `/products`, `/cart`, `/checkout`, `/admin/orders`. **Gắn `data-testid` cho mọi phần tử tương tác**. Seed sẵn sản phẩm, user STANDARD, user GOLD, tài khoản admin.
- [ ] 2B.2 Viết **18 test happy-path** trong `tests/baseline_manual/` (chỉ kiểm tra luồng cơ bản, không dùng EP/BVA/DT) và lưu kết quả coverage ban đầu vào `experiments/baseline_coverage.json`.

**DoD:** Chạy `uvicorn sut_orderbooker.server:app --port 8100` mở được đủ 5 trang; 18 baseline test chạy pass trên golden SUT; ruff sạch.

---

### PHASE 5 — Playwright E2E (3 Business Workflows) + Generator
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 8–10** · **Nhánh:** `feat/p5-playwright-e2e`

**Nhiệm vụ:**
- [ ] 5.1 Page Objects trong `tests/e2e_playwright/pages/`: `LoginPage`, `ProductsPage`, `CartPage`, `CheckoutPage`, `AdminRefundPage` (dùng `data-testid`).
- [ ] 5.2 `conftest.py`: fixture tự khởi động `sut_orderbooker.server` ở cổng ngẫu nhiên, đợi `/health`, reset dữ liệu giữa các test.
- [ ] 5.3 **WF-01:** Đăng nhập đúng + khóa tài khoản ở lần sai mật khẩu thứ 5 (kiểm tra lần 4 chưa khóa, lần 5 hiện banner locked — bắt fault `F-14`).
- [ ] 5.4 **WF-02:** Tìm kiếm sản phẩm → thêm giỏ hàng (biên 1 và 100) → áp mã `VIP20` (user GOLD) → kiểm tra tổng tiền/thuế/ship → checkout thành công (bắt fault `F-12`).
- [ ] 5.5 **WF-03:** Admin đăng nhập → hủy/hoàn tiền đơn hàng → trạng thái `REFUNDED` + tồn kho tăng lại trên UI (bắt fault `F-18`).
- [ ] 5.6 `playwright_gen.py` + `specs/workflows.yaml`: sinh script E2E từ mô tả YAML.

**DoD:** `pytest -m e2e` xanh trên golden SUT trong ≤ 30 giây, chạy 5 lần liên tiếp 0 flaky; khi bật `F-12`, `F-14`, `F-18` thì workflow tương ứng fail; ruff sạch.

---

### PHASE 6A — Risk-Based TCP + Git Churn + Coverage Analyzer + APFD Experiment
**Owner:** Hoàng · **Reviewer:** Trang · **Ngày 8–10** · **Nhánh:** `feat/p6a-risk-tcp-and-coverage`

**Nhiệm vụ:**
- [ ] 6A.1 `git_churn.py`: dùng `GitPython` tính churn (dòng thêm+sửa) của 5 commit gần nhất theo module SUT, chuẩn hóa [0,1].
- [ ] 6A.2 `risk_prioritizer.py` — `RiskTestPrioritizer(alpha=0.4, beta=0.3, gamma=0.2, delta=0.1)`: tính $R(t_i) = \alpha D_{norm} + \beta C_{norm} + \gamma F_{recent} + \delta U_{cov}$; hàm `compute_apfd(first_fault_positions, n)` và các chiến lược đối chứng (`random`, `original`, `greedy`, `risk`).
- [ ] 6A.3 `coverage_analyzer.py`: chạy `pytest --cov=sut_orderbooker --cov-branch`, parse `coverage.xml` lấy Line & Branch coverage theo từng module trước và sau tối ưu.
- [ ] 6A.4 `experiments/run_experiment.py`: bật lần lượt từng fault `F-01..F-20`, chạy toàn bộ suite, lập ma trận `fault × test`, tính APFD cho 4 chiến lược và xuất `experiments/results.json`.

**DoD:** `py experiments/run_experiment.py` xuất đầy đủ `experiments/results.json`; APFD của `risk` > `random`; ≥ 15 platform tests cho TCP & Coverage; ruff sạch.

---

### PHASE 6B — Test Report Exporter & Matplotlib Charts
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 11–12** · **Nhánh:** `feat/p6b-report-exporter`

**Nhiệm vụ:**
- [ ] 6B.1 Hiện thực `app/engine/report_exporter.py`: đọc dữ liệu từ `CoverageReport` / `experiments/results.json` và xuất **Test Optimization Report** ra định dạng **HTML** và **Markdown**.
- [ ] 6B.2 Tự động vẽ biểu đồ so sánh Line & Branch Coverage Trước/Sau và đường cong phát hiện lỗi tích lũy APFD bằng `matplotlib` (lưu vào `experiments/figures/`).

**DoD:** Xuất được file `.html` và `.md` có bảng tổng hợp + biểu đồ rõ nét; có platform tests kiểm tra nội dung báo cáo; ruff sạch.

---

### PHASE 7A — Backend FastAPI REST API + WebSocket
**Owner:** Hoàng · **Reviewer:** Trang · **Ngày 11–12** · **Nhánh:** `feat/p7a-rest-api`

- [ ] 7A.1 Hiện thực toàn bộ 11 endpoint ở Mục 4.7 trong `app/api/routes_*.py`, kết nối với engine của P3, P4, P6A, P6B.
- [ ] 7A.2 `POST /api/execute` hỗ trợ chạy suite + WebSocket `/api/ws/runs/{run_id}` đẩy tiến độ thời gian thực.
- [ ] 7A.3 Bảo vệ HITL ở tầng API: chặn mọi yêu cầu thực thi test AI chưa `APPROVED`.
- [ ] 7A.4 Viết ≥ 20 API tests bằng `TestClient`; xuất `docs/api_examples.json` cho Trang ráp UI.

**DoD:** Toàn bộ luồng upload spec → generate → review → execute → coverage → report gọi thành công qua REST API; Swagger `/docs` đầy đủ; ruff sạch.

---

### PHASE 7B — Web Workbench UI (Frontend SPA)
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 13–14** · **Nhánh:** `feat/p7b-web-workbench`

- [ ] 7B.1 Xây dựng SPA thuần HTML5/JS + Tailwind CSS + Chart.js trong `app/web/` (`index.html`, `app.js`, `styles.css`), bám thiết kế **Figure 7**.
- [ ] 7B.2 Đủ các khu vực: **Dashboard KPI** (Tổng test, Line/Branch Coverage, APFD), **Spec Upload & Test Generation** (EP/BVA/DT & AI), **HITL Code Review Editor** (xem code AI, sửa code, nút Approve / Reject), **Prioritized Queue** (bảng xếp hạng điểm rủi ro $R(t)$), **Coverage & APFD Charts** (Chart.js) và nút **Export Report**.
- [ ] 7B.3 Viết 1 bài test Playwright kiểm tra luồng thao tác trên chính Web Workbench.

**DoD:** Demo trực tiếp trọn vẹn kịch bản 5 phút trên trình duyệt tại `http://127.0.0.1:8000/`; giao diện đẹp, rõ ràng.

---

### PHASE 8 — CI/CD Hoàn Chỉnh, Docker & Đóng Gói Release
**Owner:** Hoàng · **Reviewer:** Trang · **Ngày 13–14** · **Nhánh:** `feat/p8-ci-docker`

- [ ] 8.1 Mở rộng `.github/workflows/autotestopt-ci.yml`: chạy Ruff + Platform tests + Prioritized SUT unit/Playwright tests + upload `coverage.xml` và báo cáo HTML làm artifact.
- [ ] 8.2 Viết `Dockerfile` multi-stage (cài Playwright Chromium) và `docker-compose.yml` (service `autotestopt` cổng 8000 + `orderbooker` cổng 8100).
- [ ] 8.3 Cập nhật `README.md` hoàn chỉnh khớp Appendix A.

**DoD:** GitHub Actions CI xanh toàn trình; `README.md` và cấu hình Docker sẵn sàng cho buổi bảo vệ.

---

### PHASE 9 — Đo Số Liệu Thật & Cập Nhật Báo Cáo `.docx` + Slide
**Owner:** Hoàng & Trang · **Ngày 15–16** · **Nhánh:** `docs/p9-final-report`

| Chương / Phần | Người phụ trách | Nội dung cập nhật theo kết quả thực nghiệm thật |
| :--- | :--- | :--- |
| Ch.1, Ch.2, Ch.5, Appendix A & D | **Trang** | Yêu cầu, đặc tả Use Case, cây thư mục thực tế, ảnh chụp Web Workbench thật, khai báo AI tools |
| Ch.3, Ch.4, Ch.6, Ch.7, Appendix B & C | **Hoàng** | Kiến trúc, bảng phân công 2 thành viên (Hoàng & Trang), thống kê Git thật, bảng Coverage/APFD và 20 lỗi từ `experiments/results.json` |
| Slide thuyết trình (`.pptx`) | **Hoàng & Trang** | Chia đôi 16 slides (Hoàng: Slides 1–4, 10–11, 13–16; Trang: Slides 5–9, 12) |

---

## 6. Tiêu chí nghiệm thu toàn dự án (đối chiếu Topic 5 & Rubric)

| # | Tiêu chí | Phase | Cách chứng minh |
| :-: | :--- | :-: | :--- |
| 1 | ≥ 3 kỹ thuật EP/BVA/DT sinh tự động | 3 | File `tests/generated_unit/*_ep_bva_dt.py`, test platform |
| 2 | Unit test AI + **người duyệt bắt buộc** | 4, 7A, 7B | Test chứng minh test chưa duyệt không chạy được; demo UI |
| 3 | ≥ 3 workflow UI tự động (Playwright) | 5 | `pytest -m e2e` xanh, 0 flaky |
| 4 | Ưu tiên test theo lịch sử lỗi/code change | 6A | APFD(risk) > APFD(random) trong `results.json` |
| 5 | Line & Branch coverage + biểu đồ trước/sau | 6A, 6B | `coverage.xml`, Figure 9 từ số thật |
| 6 | Test Report theo mẫu | 6B, 7B | Export HTML/MD từ UI & API |
| 7 | Chạy lại được (README/Docker/CI) | 8 | Clone sạch chạy được; CI xanh |
| 8 | Báo cáo khớp sản phẩm thật | 9 | Mọi số liệu truy ngược được tới file kết quả |

---

## 7. Việc cần làm NGAY (hôm nay)

1. **Hoàng:** Gửi file kế hoạch mới này cho **Trang**, mời Trang làm collaborator trên repo GitHub `davidhevn/Automated-Test-Generation-and-Test-Optimization-System-`, nhờ Trang review & merge PR #1 (`feat/p1-project-foundation`), gắn tag `v0.1.0`, rồi bắt đầu **Phase 2A** (code 5 module SUT OrderBooker + 20 lỗi).
2. **Trang:** Clone repo về máy, chạy lệnh kiểm tra ở Phase 1, đọc kỹ **Mục 4 (Contracts)** và bắt đầu ngay **Phase 3** (`spec_parser.py` + `combinatorial_gen.py` sinh test EP / 6-point BVA / Decision Table).

*— Hết —*
