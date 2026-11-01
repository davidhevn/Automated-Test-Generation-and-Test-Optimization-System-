# KẾ HOẠCH TRIỂN KHAI DỰ ÁN AutoTestOpt — GROUP 5 / TOPIC 5

**Đề tài:** Automated Test Generation and Test Optimization System
**Môn:** Software Engineering — GV: PhD. Nguyen Thanh Hai (ICTU)
**Tài liệu tham chiếu bắt buộc:** `Group5_Topic5_Final_Project_Report.docx` (Chương 2–6) và `1_Project_Requirements.docx` (mục Topic 5)

| Thành viên | MSSV | Vai trò chính |
| :--- | :--- | :--- |
| **Nguyen Dai Hoang** | DTC235210024 | Tech Lead / Platform & Integration (Phase 1, 4, 7A, 8) |
| **Nguyen Thanh Trung** | DTC235210057 | SUT & Experiment Engineer (Phase 2, 6) |
| **Tran Thi Huyen Trang** | DTC235340026 | Test Generation & UI Engineer (Phase 3, 5, 7B) |

> **Quy tắc vàng:** Không ai code "ngoài hợp đồng". Mọi thứ giao tiếp giữa các phase (cấu trúc thư mục, signature hàm SUT, schema spec YAML, dataclass, REST API) đã được chốt ở **Mục 4** và sẽ được Hoàng đóng băng trong **Phase 1**. Muốn đổi hợp đồng → báo cả nhóm + sửa `docs/CONTRACTS.md` trong cùng 1 PR.

---

## 1. Mục tiêu sản phẩm (tóm tắt từ yêu cầu Topic 5)

1. Áp dụng ≥ 3 kỹ thuật thiết kế test: **EP, BVA (6 điểm), Decision Table**.
2. Sinh unit test tự động (`pytest`) từ đặc tả **và/hoặc AI**, **bắt buộc có bước người duyệt (HITL)** trước khi test được chạy.
3. Test UI tự động (**Playwright**) cho **≥ 3 workflow**: WF-01 Login + khóa tài khoản, WF-02 Giỏ hàng + coupon + checkout, WF-03 Admin refund + restock.
4. **Ưu tiên thứ tự chạy test** theo lịch sử lỗi + thay đổi mã nguồn (Git churn); đo bằng **APFD**.
5. Đo **Line & Branch coverage**, xuất **Test Report** + biểu đồ coverage **trước/sau** tối ưu.
6. Hệ thống đích (SUT): **OrderBooker** (e-commerce mini) có **20 lỗi cài sẵn (F-01 … F-20)** để đánh giá khả năng phát hiện lỗi.

---

## 2. Bảng phân công tổng thể

| Phase | Tên | Owner | Reviewer (duyệt PR) | Độ lớn | Phụ thuộc |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **1** | Khung dự án, hạ tầng, hợp đồng giao tiếp | **Hoàng** | Trung | S | — |
| **2** | SUT OrderBooker + 20 seeded faults + baseline test | **Trung** | Trang | L | P1 |
| **3** | Engine sinh test EP / BVA / Decision Table + Spec parser | **Trang** | Hoàng | M | P1 |
| **4** | AI Synthesizer + AST Guard + HITL | **Hoàng** | Trung | M | P1 |
| **5** | Playwright E2E (3 workflow) + sinh E2E từ spec | **Trang** | Hoàng | M | P2 (web UI của SUT) |
| **6** | Risk-based TCP + Git churn + Coverage + Experiment APFD | **Trung** | Trang | L | P2, P3 (P4, P5 cho dữ liệu đầy đủ) |
| **7A** | Backend REST API + WebSocket | **Hoàng** | Trung | M | P3, P4, P6 (dùng mock trước) |
| **7B** | Web Workbench (UI + HITL diff editor + Chart.js) | **Trang** | Hoàng | L | 7A (dùng mock API trước) |
| **8** | CI/CD, Docker, README, đóng gói | **Hoàng** | Trung | M | tất cả |
| **9** | Đo số liệu thật & cập nhật báo cáo `.docx` | **Cả 3** | chéo | M | tất cả |

**Khối lượng:** Hoàng = P1 + P4 + P7A + P8 · Trung = P2 + P6 · Trang = P3 + P5 + P7B. P9 chia theo chương (xem Mục 6).

### Lịch đề xuất (tính theo ngày làm việc kể từ ngày bắt đầu)

| Ngày | Hoàng | Trung | Trang |
| :---: | :--- | :--- | :--- |
| 1–2 | **PHASE 1** (chặn cả nhóm — ưu tiên số 1) | Đọc report Ch.2–3 + `docs/CONTRACTS.md` (draft) | Đọc report Ch.2–3 + nghiên cứu EP/BVA/DT |
| 3–7 | **PHASE 4** AI + HITL | **PHASE 2** SUT + faults | **PHASE 3** EP/BVA/DT |
| 8–10 | **PHASE 7A** REST API | **PHASE 6** (bắt đầu: churn, coverage) | **PHASE 5** Playwright |
| 11–13 | **PHASE 8** CI/Docker (song song) | **PHASE 6** (experiment, APFD) | **PHASE 7B** Web UI |
| 14 | Tích hợp end-to-end, fix bug chéo | Tích hợp | Tích hợp |
| 15–16 | **PHASE 9** cập nhật report | **PHASE 9** | **PHASE 9** |

> Ngày 3 là mốc quan trọng: Phase 1 phải **merge xong vào `main` và tag `v0.1.0`** thì Trung và Trang mới bắt đầu code được.

---

## 3. Quy ước làm việc chung (BẮT BUỘC)

### 3.1 Git workflow (Feature-Branch + Pull Request — Topic 4)
- Nhánh `main` luôn **xanh** (CI pass). **Cấm push trực tiếp lên `main`.**
- Đặt tên nhánh: `feat/<phase>-<mô-tả-ngắn>`, ví dụ `feat/p2-sut-pricing-engine`, `fix/p3-bva-off-by-one`.
- **Commit theo Conventional Commits** + gắn issue: `feat(bva): implement 6-point boundary generator [#12]`
  Loại: `feat`, `fix`, `test`, `refactor`, `docs`, `ci`, `chore`.
- Mỗi PR: ≤ ~400 dòng thay đổi nếu có thể; có mô tả, checklist DoD của phase; **ít nhất 1 người khác duyệt** (theo cột Reviewer) và CI xanh mới được merge (Squash and merge).
- Tag baseline: `v0.1.0` (sau P1) · `v0.5.0` (sau P2–P4) · `v0.9.0` (sau P5–P7) · `v1.0.0` (sau P8–P9).
- Mỗi người **tự tạo GitHub Issue** cho từng đầu việc trong phase của mình (label `phase-N`) và đóng bằng PR.

### 3.2 Môi trường & code style
- **Python 3.12**, virtualenv `.venv` tại gốc repo. Windows: `py -3.12 -m venv .venv` rồi `.venv\Scripts\activate`.
- Lint/format: **`ruff check .`** phải **0 lỗi** trước khi mở PR (cấu hình trong `pyproject.toml`).
- Type hints bắt buộc cho hàm public; docstring tiếng Anh ngắn gọn (báo cáo viết tiếng Anh).
- Không commit: `.env`, `*.db`, `htmlcov/`, `coverage.xml`, `.venv/`, `__pycache__/`.
- API key (Gemini) **chỉ** để trong `.env` (đã `.gitignore`).

### 3.3 Quy ước test
- Marker pytest: `@pytest.mark.platform` (test của AutoTestOpt), `unit` (test SUT), `e2e` (Playwright), `generated` (test do tool sinh ra).
- Quy tắc **TDD (Red → Green → Refactor)**: viết test lỗi trước, rồi mới code. Mỗi người **ghi lại ≥ 3 chu kỳ TDD** (test name, thay đổi code, refactor) vào `docs/TDD_LOG.md` — dùng làm bằng chứng cho báo cáo Bảng 12.
- Tên test: `test_<thành_phần>_<hành_vi>_<điều_kiện>`.
- Coverage nội bộ của platform (`app/`) mục tiêu ≥ 85% line.

### 3.4 Họp & giao tiếp
- Daily stand-up 10 phút (chat nhóm): *Hôm qua làm gì – Hôm nay làm gì – Vướng gì*.
- Cuối mỗi phase: demo 5 phút + cập nhật `docs/PROGRESS.md` (✅/🔄/⛔).
- Vướng quá 2 giờ → báo ngay, không chờ tới stand-up.

---

## 4. HỢP ĐỒNG GIAO TIẾP GIỮA CÁC PHASE (Contracts)

> Phần này là "nguồn sự thật". Hoàng sẽ chép nguyên văn vào `docs/CONTRACTS.md` ở Phase 1.

### 4.1 Cấu trúc thư mục chuẩn

```
autotestopt-system/
├── app/
│   ├── main.py · config.py · db.py
│   ├── models/entities.py
│   ├── engine/
│   │   ├── interfaces.py          # dataclass + Protocol dùng chung (P1)
│   │   ├── spec_parser.py         # P3
│   │   ├── combinatorial_gen.py   # P3
│   │   ├── ai_synthesizer.py      # P4
│   │   ├── playwright_gen.py      # P5
│   │   ├── git_churn.py           # P6
│   │   ├── risk_prioritizer.py    # P6
│   │   ├── coverage_analyzer.py   # P6
│   │   └── report_exporter.py     # P6
│   ├── api/ routes_spec.py · routes_generation.py · routes_review.py · routes_execution.py   # P7A
│   └── web/ index.html · app.js · styles.css                                                 # P7B
├── sut_orderbooker/               # P2
│   ├── pricing_engine.py · inventory_service.py · checkout_controller.py
│   ├── auth_service.py · refund_service.py · faults.py · server.py · web_ui/
├── specs/ pricing.spec.yaml · inventory.spec.yaml · workflows.yaml
├── tests/ platform/ · baseline_manual/ · generated_unit/ · e2e_playwright/{pages/}
├── experiments/ run_experiment.py
├── docs/ CONTRACTS.md · TDD_LOG.md · PROGRESS.md
├── .github/ workflows/autotestopt-ci.yml · PULL_REQUEST_TEMPLATE.md
└── Dockerfile · docker-compose.yml · pyproject.toml · requirements.txt · requirements-dev.txt · .env.example · README.md
```

### 4.2 Dataclass & interface dùng chung — `app/engine/interfaces.py` (Hoàng viết ở P1)

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol

class Technique(str, Enum):
    EP = "EP"; BVA = "BVA"; DT = "DT"; AI = "AI"; UI = "UI"

class ReviewStatus(str, Enum):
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
    decision_table:          # → Decision Table (có thể sinh tự động bằng tích Descartes + expected)
      conditions: [tier, coupon, is_flash_sale]
      rules:
        - {when: {tier: GOLD, coupon: VIP20, is_flash_sale: false}, expect: 0.20}
        # ... đủ 18 rule (3×3×2)
```

### 4.4 SUT OrderBooker — API công khai (Trung hiện thực ở P2, Trang dùng ngay để sinh test)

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

> Trung được phép tinh chỉnh chi tiết nhưng **phải cập nhật bảng này + `specs/*.yaml` + báo Trang** trong cùng PR.

### 4.5 Fault injection — `sut_orderbooker/faults.py` (Trung)
```python
def is_active(fault_id: str) -> bool:   # đọc env FAULTS="F01,F05,..." ; mặc định rỗng = bản đúng (golden)
```
Mỗi lỗi F-01…F-20 (bảng ở Phụ lục C của report) là **một nhánh `if faults.is_active("F01"):`** làm sai hành vi. Danh sách mô tả đầy đủ nằm trong report Appendix C — Trung bám đúng ID/mô tả để số liệu báo cáo khớp.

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

## 5. CHI TIẾT TỪNG PHASE

---

### PHASE 1 — Khung dự án, hạ tầng & hợp đồng giao tiếp
**Owner:** Hoàng · **Reviewer:** Trung · **Thời gian:** Ngày 1–2 · **Nhánh:** `feat/p1-project-foundation`
**Vì sao quan trọng:** Đây là phase **chặn** cả nhóm. Hoàn thành chất lượng ở đây giúp Trung & Trang code song song mà không dẫm chân nhau.

**Mục tiêu:** Repo chạy được từ con số 0 bằng 3 lệnh, có CI xanh, có đủ khung + hợp đồng để P2/P3/P4 bắt đầu ngay.

**Nhiệm vụ (checklist):**

- [ ] **1.1 Khởi tạo repo**
  - Clone repo rỗng về máy, dùng repo GitHub đã có `davidhevn/Automated-Test-Generation-and-Test-Optimization-System-` và thêm Trung, Trang làm collaborator.
  - Bật **branch protection cho `main`**: yêu cầu PR + 1 review + status check CI.
  - Thêm `.gitignore` (Python, `.venv`, `.env`, `*.db`, `htmlcov`, `coverage.xml`, `.pytest_cache`, `node_modules`).
- [ ] **1.2 Tạo cây thư mục** theo Mục 4.1 (mỗi package có `__init__.py`; file chưa làm để trống kèm docstring "Owner: Phase N").
- [ ] **1.3 `pyproject.toml`**
  - `[tool.pytest.ini_options]`: `testpaths`, `markers` (platform/unit/e2e/generated), `addopts = "-ra"`.
  - `[tool.coverage.run]`: `branch = true`, `source = ["app", "sut_orderbooker"]`; `[tool.coverage.report]`: `show_missing = true`.
  - `[tool.ruff]`: `line-length = 100`, `target-version = "py312"`, chọn rule `E,F,I,UP,B`.
- [ ] **1.4 Dependencies**
  - `requirements.txt`: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `SQLAlchemy`, `pyyaml`, `GitPython`, `google-genai`, `python-multipart`, `jinja2`, `numpy`, `matplotlib`, `playwright`.
  - `requirements-dev.txt`: `-r requirements.txt`, `pytest`, `pytest-cov`, `pytest-asyncio`, `httpx`, `ruff`, `coverage`.
  - Ghim phiên bản (`==`) sau khi cài thử thành công; chạy `playwright install chromium`.
- [ ] **1.5 Cấu hình** — `.env.example` (`LLM_PROVIDER=mock`, `GEMINI_API_KEY=`, `GEMINI_MODEL=gemini-2.5-flash`, `DATABASE_URL=sqlite:///./autotestopt.db`, `FAULTS=`) và `app/config.py` dùng `pydantic-settings` (`Settings`, hàm `get_settings()` có cache).
- [ ] **1.6 Database** — `app/db.py` (engine SQLite bật WAL qua event `connect`, `SessionLocal`, `get_session` dependency, `init_db()`), `app/models/entities.py` (6 bảng ở Mục 4.6 + schema Pydantic tương ứng).
- [ ] **1.7 Interfaces** — `app/engine/interfaces.py` đúng Mục 4.2 (`Technique`, `ReviewStatus`, `GeneratedTest`, `LLMProvider`, `ReviewRequiredError`).
- [ ] **1.8 FastAPI skeleton** — `app/main.py` với `GET /api/health` → `{"status":"ok","version":"0.1.0"}`; 4 router rỗng trong `app/api/` trả `501 Not Implemented` cho từng endpoint ở Mục 4.7 (để Trang làm UI/mock được ngay).
- [ ] **1.9 Stub SUT** — tạo `sut_orderbooker/*.py` chỉ gồm **signature + docstring + `raise NotImplementedError`** đúng Mục 4.4, cùng `faults.py` hoàn chỉnh (hàm `is_active`) để Trung điền logic ở P2 và Trang import được từ P3.
- [ ] **1.10 Spec mẫu** — `specs/pricing.spec.yaml` với đúng 2 hàm ví dụ (`validate_quantity`, `calculate_discount` đủ 18 rule) để Trang test parser ngay.
- [ ] **1.11 Test khung (TDD)** — `tests/platform/`: `test_health.py` (TestClient), `test_config.py`, `test_db_roundtrip.py` (insert/select từng bảng, in-memory SQLite), `test_interfaces.py` (enum, dataclass mặc định). Viết test **trước**, ghi ≥ 3 chu kỳ vào `docs/TDD_LOG.md`.
- [ ] **1.12 CI skeleton** — `.github/workflows/autotestopt-ci.yml`: checkout → setup Python 3.12 → `pip install -r requirements-dev.txt` → `ruff check .` → `pytest -m platform --cov=app --cov-branch`. (Phase 8 sẽ mở rộng thêm Playwright/Docker.)
- [ ] **1.13 Tài liệu & quy trình** — `README.md` (mô tả, cách setup 3 lệnh, cách chạy server + test), `docs/CONTRACTS.md` (chép Mục 4), `docs/PROGRESS.md`, `CONTRIBUTING.md` (Mục 3), `.github/PULL_REQUEST_TEMPLATE.md` (checklist DoD), tạo labels `phase-1` … `phase-9`.
- [ ] **1.14 Bàn giao** — mở PR → Trung review → merge → **tag `v0.1.0`** → nhắn nhóm kèm link repo, hướng dẫn clone + chạy `pytest -m platform` và `uvicorn app.main:app --reload`; giải đáp 15 phút nếu ai vướng setup.

**Lệnh kiểm tra nhanh (Windows PowerShell):**
```powershell
git clone https://github.com/davidhevn/Automated-Test-Generation-and-Test-Optimization-System-.git
cd Automated-Test-Generation-and-Test-Optimization-System-
py -3.12 -m venv .venv ; .venv\Scripts\activate
pip install -r requirements-dev.txt ; playwright install chromium
copy .env.example .env
ruff check . ; pytest -m platform --cov=app --cov-branch
uvicorn app.main:app --reload     # mở http://127.0.0.1:8000/api/health và /docs
```

**Definition of Done (Phase 1):**
- [ ] Clone mới + 3 lệnh ở trên chạy **không lỗi** trên máy Trung và Trang.
- [ ] `ruff check .` = 0 lỗi; `pytest -m platform` xanh; coverage `app/` ≥ 85%.
- [ ] CI GitHub Actions xanh trên `main`; branch protection đã bật.
- [ ] `/api/health` trả 200; `/docs` hiển thị đủ endpoint ở Mục 4.7 (trả 501).
- [ ] `docs/CONTRACTS.md`, README, CONTRIBUTING, PR template đã có.
- [ ] Đã merge PR, tag `v0.1.0`, thông báo nhóm.

**Sản phẩm bàn giao:** repo khung + hợp đồng; **Không** cần có logic nghiệp vụ.

---

### PHASE 2 — SUT OrderBooker + 20 seeded faults + baseline test
**Owner:** Trung · **Reviewer:** Trang · **Ngày 3–7** · Nhánh: `feat/p2-sut-orderbooker`

**Mục tiêu:** Có hệ thống đích đúng nghiệp vụ (bản golden) và cơ chế bật từng lỗi để đo khả năng phát hiện lỗi; có 18 test thủ công làm mốc "trước tối ưu".

**Nhiệm vụ:**
- [ ] 2.1 Hiện thực `pricing_engine.py` theo Mục 4.4 (golden, không lỗi).
- [ ] 2.2 `inventory_service.py` (kho in-memory + khóa luồng `threading.Lock`; reserve/release/restock; rollback).
- [ ] 2.3 `auth_service.py` (băm mật khẩu `hashlib`/`secrets`, đếm đăng nhập sai, khóa ở lần 5, JWT/session token đơn giản).
- [ ] 2.4 `checkout_controller.py` (giỏ → đơn hàng, gọi `PaymentGateway` giả lập có thể timeout, chống thanh toán trùng bằng idempotency key).
- [ ] 2.5 `refund_service.py` (cửa sổ 30 ngày, refund ≤ đã trả, audit log).
- [ ] 2.6 **Fault injection**: gắn đủ **F-01…F-20** theo bảng Appendix C của report (đúng module/mô tả). Mỗi lỗi bọc bằng `faults.is_active("Fxx")`. Viết `tests/platform/test_faults_registry.py` kiểm tra: bật từng fault thì hành vi **khác** golden ở đúng 1 chỗ; mặc định không bật fault nào.
- [ ] 2.7 `server.py` + `web_ui/` (FastAPI + Jinja2): trang `/login`, `/products` (tìm kiếm), `/cart`, `/checkout`, `/admin/orders` (refund). **Gắn `data-testid` cho mọi phần tử tương tác** (Trang cần cho Playwright). Seed dữ liệu: vài sản phẩm, user thường, user GOLD, admin.
- [ ] 2.8 `tests/baseline_manual/` — **đúng 18 test happy-path** (không dùng kỹ thuật EP/BVA/DT) → dùng đo coverage "trước". Chạy `pytest --cov=sut_orderbooker --cov-branch` và lưu số liệu vào `experiments/baseline_coverage.json`.
- [ ] 2.9 Ghi ≥ 3 chu kỳ TDD vào `docs/TDD_LOG.md`.

**DoD:** golden pass 18 baseline test; mỗi fault bật riêng làm ≥ 1 test (do P3/P4 sinh sau này) có thể phát hiện — kiểm bằng test registry; server UI chạy `uvicorn sut_orderbooker.server:app --port 8100` mở được 5 trang; `ruff` sạch; PR đã merge; tag `v0.5.0` chờ P3–P4.

---

### PHASE 3 — Engine sinh test EP / BVA / Decision Table
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 3–7** · Nhánh: `feat/p3-combinatorial-engine`

**Mục tiêu:** Từ spec YAML tự sinh test case + ghi thành file pytest chạy được trên SUT.

**Nhiệm vụ:**
- [ ] 3.1 `spec_parser.py`: `load_spec(path)->ModuleSpec` (validate bằng Pydantic: thiếu `min/max`, enum rỗng… → báo lỗi rõ ràng); `extract_signatures(py_file)->list[FunctionSignature]` bằng `ast` (tên, tham số, type hint, docstring, các điều kiện `if`).
- [ ] 3.2 `combinatorial_gen.py` — `CombinatorialTestGenerator`:
  - **EP:** 3 phân vùng/tham số số (dưới min, hợp lệ, trên max) + mỗi giá trị enum; chọn đại diện.
  - **BVA 6 điểm:** `min-step, min, min+step, max-step, max, max+step`.
  - **Decision Table:** tích Descartes các điều kiện, lấy `expect` từ rule trong spec; **phát hiện rule thiếu/trùng/mâu thuẫn** và báo lỗi.
  - Trả `list[GeneratedTest]` (Mục 4.2).
- [ ] 3.3 `write_pytest_file(tests, out_path)` → sinh file `tests/generated_unit/test_<module>_ep_bva_dt.py` dùng `@pytest.mark.parametrize` + ids dễ đọc; trường hợp `expected={"raises": ...}` dùng `pytest.raises`; **từ chối test AI chưa APPROVED** (`ReviewRequiredError`).
- [ ] 3.4 **Expected oracle:** lấy từ spec; test chạy trên **golden SUT phải pass 100%**.
- [ ] 3.5 CLI nhỏ: `py -m app.engine.combinatorial_gen specs/pricing.spec.yaml --out tests/generated_unit/`.
- [ ] 3.6 Test platform ≥ 20 test cho parser + generator (kể cả trường hợp biên: `min==max`, enum 1 phần tử, spec lỗi). TDD log ≥ 3 chu kỳ.

**DoD:** sinh ≥ 40 test từ `pricing.spec.yaml` + `inventory/auth` spec; golden pass 100%; khi bật F-01/F-02 (biên số lượng) thì **có test fail** (phát hiện lỗi); coverage engine ≥ 85%; ruff sạch.

---

### PHASE 4 — AI Synthesizer + AST Guard + HITL
**Owner:** Hoàng · **Reviewer:** Trung · **Ngày 3–7** · Nhánh: `feat/p4-ai-synthesizer-hitl`

**Mục tiêu:** Sinh unit test bằng LLM một cách **an toàn**, có kiểm tra tự động + **bắt buộc người duyệt**; chạy được **offline**.

**Nhiệm vụ:**
- [ ] 4.1 `LLMProvider` hiện thực: `MockProvider` (template tất định theo AST: sinh parametrize cho nhánh `if`, ngoại lệ, biên — **mặc định**, không cần mạng) và `GeminiProvider` (`google-genai`, model `gemini-2.5-flash`, timeout + retry 2 lần, đọc key từ `.env`). Chọn bằng `LLM_PROVIDER`.
- [ ] 4.2 Prompt builder: từ chữ ký/AST/docstring/predicates của hàm (dùng `extract_signatures` của P3 — nếu chưa xong, tạm dùng `ast` trực tiếp) → prompt yêu cầu **chỉ trả mã pytest**, không giải thích.
- [ ] 4.3 `AITestSynthesizer.validate_and_stage_candidate()`:
  - `ast.parse` thành công, có `assert` hoặc `pytest.raises`;
  - **blocklist** import/lệnh nguy hiểm: `os.system`, `subprocess`, `eval`, `exec`, `open(` ghi file, `socket`, `requests`…;
  - dry-run trong subprocess có **timeout**;
  - kết quả `review_status = PENDING_REVIEW`.
- [ ] 4.4 **HITL service:** lưu `TestCase` vào DB; `approve(id, reviewer)`, `reject(id, reason)`, `edit(id, new_code, reviewer)` (sửa xong phải validate lại rồi mới APPROVED). Chỉ `APPROVED` mới được `write_pytest_file` ghi vào `tests/generated_unit/test_<module>_ai_hitl.py`.
- [ ] 4.5 Test platform ≥ 15: syntax lỗi bị chặn, không assert bị chặn, import nguy hiểm bị chặn, **test AI chưa duyệt KHÔNG bao giờ được ghi/chạy**, edit→validate lại, Mock/Gemini chọn đúng provider (Gemini test bằng fake).
- [ ] 4.6 Sinh thử ≥ 26 test AI cho `inventory_service`/`checkout_controller`, duyệt bằng tay, ghi tỷ lệ hợp lệ thô (raw) vs sau duyệt vào `experiments/ai_synthesis_stats.json` (dùng cho báo cáo Bảng 15).

**DoD:** chạy offline đầu-cuối: generate → PENDING → approve → file xuất hiện → pytest chạy được; ràng buộc HITL có test chứng minh; ruff sạch; không lộ API key.

---

### PHASE 5 — Playwright E2E (3 workflow)
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 8–10** · Nhánh: `feat/p5-playwright-e2e` · **Cần:** web UI SUT của Trung (P2.7)

**Nhiệm vụ:**
- [ ] 5.1 Page Objects trong `tests/e2e_playwright/pages/`: `LoginPage`, `ProductsPage`, `CartPage`, `CheckoutPage`, `AdminRefundPage` (chỉ dùng `data-testid`).
- [ ] 5.2 `conftest.py`: fixture khởi động `sut_orderbooker.server` ở **cổng ngẫu nhiên** (subprocess/uvicorn thread), đợi `/health`, dọn dẹp; fixture `page` headless Chromium; reset dữ liệu giữa các test.
- [ ] 5.3 **WF-01:** đăng nhập đúng → vào trang chủ; sai mật khẩu 5 lần liên tiếp → hiện banner "locked" **ở lần thứ 5** (kiểm cả lần 4 chưa khóa).
- [ ] 5.4 **WF-02:** tìm sản phẩm → thêm vào giỏ (kiểm biên số lượng 1 và 100) → áp `VIP20` bằng user GOLD → kiểm tổng tiền/thuế/ship trên DOM → checkout → mã đơn hiển thị.
- [ ] 5.5 **WF-03:** admin đăng nhập → mở đơn → refund → trạng thái `REFUNDED` + tồn kho tăng đúng.
- [ ] 5.6 `playwright_gen.py` + `specs/workflows.yaml`: sinh test E2E từ mô tả step (`goto/fill/click/expect_text/expect_visible`) → file `test_generated_workflows.py`; có test platform cho generator.
- [ ] 5.7 Ổn định: không `sleep` cứng, dùng auto-wait/`expect`; chạy 10 lần liên tiếp **0 flaky**; mỗi test có timeout; lỗi thì lưu screenshot/trace vào `test-artifacts/`.

**DoD:** `pytest -m e2e` xanh trên golden, 3 workflow đều có assert nội dung; khi bật F-12/F-14/F-18 thì workflow tương ứng **fail**; tổng thời gian suite ≤ 30 giây; ruff sạch.

---

### PHASE 6 — Risk-based TCP + Git churn + Coverage + Experiment (APFD)
**Owner:** Trung · **Reviewer:** Trang · **Ngày 8–13** · Nhánh: `feat/p6-prioritization-coverage`

**Nhiệm vụ:**
- [ ] 6.1 `git_churn.py`: dùng `GitPython` tính churn (dòng thêm+sửa) của **5 commit gần nhất** theo module SUT, chuẩn hóa [0,1]; có fallback khi repo chưa đủ commit.
- [ ] 6.2 **Lịch sử lỗi** (`DefectRecord`): nạp từ kết quả experiment/lần chạy trước; chuẩn hóa mật độ + mức độ nghiêm trọng về [0,1].
- [ ] 6.3 `risk_prioritizer.py` — `RiskTestPrioritizer(alpha=0.4, beta=0.3, gamma=0.2, delta=0.1)`:
  `R(t) = α·D_norm + β·C_norm + γ·F_recent + δ·U_cov`; `prioritize()`; `compute_apfd(first_fault_positions, n)` đúng công thức `1 − ΣTF/(n·m) + 1/(2n)`; baseline **Random** (seed cố định) và **Coverage-Greedy (additional)**.
- [ ] 6.4 `coverage_analyzer.py`: chạy `pytest --cov=sut_orderbooker --cov-branch --cov-context=test`, parse `coverage.xml` → line/branch % theo module; hỗ trợ so sánh **before/after**; trích dòng đã phủ theo từng test (cho Greedy).
- [ ] 6.5 `experiments/run_experiment.py`: với **mỗi fault F-xx**: bật riêng → chạy toàn bộ suite (baseline + generated + AI approved + e2e) → ghi ma trận fault×test (test nào bắt được) → tính APFD cho 4 chiến lược (`random`, `original`, `greedy`, `risk`) → xuất `experiments/results.json` (số fault bắt được, rank phát hiện đầu tiên từng fault, APFD, % suite để bắt 50%/100% lỗi).
- [ ] 6.6 `report_exporter.py`: xuất **Test Report** HTML + Markdown theo mẫu (tóm tắt, kết quả, coverage trước/sau, APFD) và vẽ biểu đồ matplotlib tái tạo **Figure 9** từ số liệu thật (`experiments/figures/`).
- [ ] 6.7 Test platform ≥ 20 (APFD với ví dụ tay tính được, score đơn điệu theo trọng số, churn fallback, parse coverage XML mẫu).

**DoD:** chạy 1 lệnh `py experiments/run_experiment.py` ra đủ JSON + biểu đồ + report; APFD của `risk` **> random**; mọi số liệu truy ngược được tới file kết quả; ruff sạch.

---

### PHASE 7A — Backend REST API + WebSocket
**Owner:** Hoàng · **Reviewer:** Trung · **Ngày 8–10** · Nhánh: `feat/p7a-rest-api`

- [ ] 7A.1 Hiện thực đủ endpoint ở Mục 4.7, nối với engine của P3/P4/P6 (inject qua dependency); Pydantic request/response, mã lỗi chuẩn (400/404/409/422).
- [ ] 7A.2 `POST /execute` chạy nền (`BackgroundTasks`/thread) + **WebSocket `/api/ws/runs/{run_id}`** đẩy tiến độ (`{"done": n, "total": m, "last_test": "...", "status": "..."}`).
- [ ] 7A.3 Bảo vệ HITL ở tầng API: không có API nào cho phép chạy test AI chưa `APPROVED`.
- [ ] 7A.4 Phục vụ static `app/web/` tại `/`; CORS cấu hình; OpenAPI tại `/docs`.
- [ ] 7A.5 Test API bằng `httpx`/`TestClient` ≥ 25 test (happy path + lỗi + HITL + WebSocket).
- [ ] **Giao Trang bản mock sớm:** ngày 4, đẩy `docs/api_examples.json` (mẫu response từng endpoint) để Trang dựng UI không phải chờ.

**DoD:** toàn bộ luồng generate → review → execute → coverage → report gọi được qua API; Swagger đầy đủ; ruff sạch.

### PHASE 7B — Web Workbench (UI)
**Owner:** Trang · **Reviewer:** Hoàng · **Ngày 11–13** (có thể bắt đầu dựng khung bằng mock từ ngày 8) · Nhánh: `feat/p7b-web-workbench`

- [ ] 7B.1 SPA thuần HTML/JS + Tailwind + Chart.js (không cần build step), bám **mockup Figure 7** của report.
- [ ] 7B.2 Màn hình: **Dashboard** (số test, coverage, APFD), **Spec Upload**, **Generated Tests** (lọc theo EP/BVA/DT/AI/UI), **HITL Review** (xem code, **diff** trước/sau khi sửa, nút Approve/Reject/Edit), **Prioritized Queue** (điểm rủi ro từng test), **Execution** (thanh tiến độ qua WebSocket), **Coverage** (biểu đồ cột before/after line & branch), **Export Report**.
- [ ] 7B.3 Xử lý trạng thái loading/lỗi/rỗng; responsive tối thiểu 1280px; có `data-testid` để test UI.
- [ ] 7B.4 1 test Playwright cho chính Workbench (upload spec → generate → approve 1 test AI → thấy trong danh sách).

**DoD:** demo trọn kịch bản 5 phút trên UI không cần dùng Swagger; ruff sạch (nếu có Python); ảnh chụp màn hình thật dùng thay Figure 7.

---

### PHASE 8 — CI/CD, Docker, đóng gói
**Owner:** Hoàng · **Reviewer:** Trung · **Ngày 11–14** · Nhánh: `feat/p8-ci-docker`

- [ ] 8.1 Mở rộng `autotestopt-ci.yml` đúng Appendix B: `fetch-depth: 0` → Ruff → tính thứ tự TCP → pytest (unit + e2e) với `--cov --cov-branch` → upload `coverage.xml`, `htmlcov/`, `test-results.xml`, report HTML làm artifact.
- [ ] 8.2 `Dockerfile` multi-stage (builder → runtime `python:3.12-slim`, cài Chromium bằng `playwright install --with-deps chromium`), `docker-compose.yml` (service `autotestopt` cổng 8000 + service `orderbooker` cổng 8100), healthcheck.
- [ ] 8.3 README hoàn chỉnh (kiến trúc, setup, chạy demo, chạy experiment, troubleshooting) khớp **Appendix A**.
- [ ] 8.4 Badge CI, tag `v1.0.0`, release notes.
- [ ] 8.5 Nếu máy có Docker: build + chạy thử thật; nếu không: ghi rõ "chưa verify Docker" trong README.

**DoD:** CI xanh trên `main`; clone sạch chạy theo README thành công; artifact coverage/report tải được từ CI.

---

### PHASE 9 — Đo số liệu thật & cập nhật báo cáo `.docx`
**Cả nhóm** · **Ngày 15–16** · Nhánh: `docs/p9-final-report`

> ⚠️ Các con số trong bản report hiện tại (Line 51.4%→94.2%, Branch 39.2%→89.6%, APFD 0.892, 86 test, 86 commit, 18 PR, link GitHub…) là **số minh họa**. **Bắt buộc thay bằng số đo thật** từ `experiments/results.json`, `git log`, GitHub — không được nộp số không có nguồn.

| Chương / mục | Người cập nhật | Nội dung cần sửa theo số thật |
| :--- | :--- | :--- |
| Ch.1–2, Appendix D | Trang | Phạm vi, yêu cầu; **khai báo AI tools đúng thực tế sử dụng** |
| Ch.3 (thiết kế) | Hoàng | Khớp kiến trúc thực (nếu khác sơ đồ → vẽ lại) + ảnh chụp UI thật thay Figure 7 |
| Ch.4 (kế hoạch, RACI, Git) | Hoàng | Phân công theo file này; số commit/PR/tag **lấy từ `git shortlog`/GitHub**; URL repo thật |
| Ch.5 (cài đặt) | Trang + Hoàng | Cây thư mục, code excerpt **trích từ code thật**, phiên bản thư viện thật |
| Ch.6 + Figure 9 + Bảng 13–16 | Trung | Coverage trước/sau, APFD, tỷ lệ AI hợp lệ, thời gian chạy — từ `results.json` |
| Appendix B, C | Trung | YAML CI thật, bảng 20 fault với rank phát hiện thật |
| Ch.7 + Tài liệu tham khảo | Cả nhóm | Kết luận khớp kết quả thật |

Mỗi người sửa script build tương ứng rồi tạo lại `.docx`; Hoàng gộp, kiểm tra định dạng (Times New Roman 12, giãn dòng 1.3, đánh số trang) và nộp.

---

## 6. Tiêu chí nghiệm thu toàn dự án (đối chiếu Topic 5 & Rubric)

| # | Tiêu chí | Phase | Cách chứng minh |
| :-: | :--- | :-: | :--- |
| 1 | ≥ 3 kỹ thuật EP/BVA/DT sinh tự động | 3 | File `tests/generated_unit/*_ep_bva_dt.py`, test platform |
| 2 | Unit test AI + **người duyệt bắt buộc** | 4, 7A, 7B | Test chứng minh test chưa duyệt không chạy được; demo UI |
| 3 | ≥ 3 workflow UI tự động (Playwright) | 5 | `pytest -m e2e` xanh, 0 flaky |
| 4 | Ưu tiên test theo lịch sử lỗi/code change | 6 | APFD(risk) > APFD(random) trong `results.json` |
| 5 | Line & Branch coverage + biểu đồ trước/sau | 6 | `coverage.xml`, Figure 9 từ số thật |
| 6 | Test Report theo mẫu | 6, 7 | Export HTML/MD từ UI & API |
| 7 | Chạy lại được (README/Docker/CI) | 8 | Clone sạch chạy được; CI xanh |
| 8 | Báo cáo khớp sản phẩm thật | 9 | Mọi số liệu truy ngược được tới file kết quả |

---

## 7. Rủi ro & cách xử lý

| Rủi ro | Xác suất | Giảm thiểu | Phụ trách |
| :--- | :-: | :--- | :-: |
| Phase 1 chậm → cả nhóm bị chặn | Trung bình | Chốt trong 2 ngày; ưu tiên khung + hợp đồng, bỏ phần "đẹp" sang P8 | Hoàng |
| Hợp đồng SUT/spec đổi giữa chừng | Cao | Mọi thay đổi qua PR sửa `CONTRACTS.md` + báo nhóm | Cả nhóm |
| Không có Gemini API key / hết quota | Cao | `MockProvider` làm mặc định; Gemini là tùy chọn | Hoàng |
| Test Playwright flaky | Trung bình | Dùng `data-testid` + auto-wait, không sleep cứng, chạy 10 lần liên tiếp để kiểm | Trang |
| APFD thực nghiệm không đẹp như report cũ | Cao | Chấp nhận số thật; chỉnh trọng số α,β,γ,δ hợp lý và ghi lại | Trung |
| Merge conflict | Thấp | Mỗi người sở hữu thư mục riêng (Mục 4.1); rebase `main` mỗi ngày | Cả nhóm |
| Không có Docker trên máy | Trung bình | Viết Dockerfile, ghi rõ trạng thái verify | Hoàng |

---

## 8. Việc cần làm NGAY (hôm nay)

1. **Hoàng:** bắt đầu Phase 1 — tạo repo GitHub, mời Trung & Trang, làm theo checklist 1.1 → 1.14.
2. **Trung & Trang:** đọc kỹ **Mục 4 (Contracts)** và Chương 2–3 của report; ghi chú mọi điểm chưa rõ gửi Hoàng **trước khi Phase 1 đóng băng** (trong vòng 1 ngày).
3. **Cả nhóm:** tạo tài khoản GitHub (nếu chưa), cài **Python 3.12, Git, VS Code**; chạy thử `py -3.12 --version` và `git --version`.

*— Hết —*
