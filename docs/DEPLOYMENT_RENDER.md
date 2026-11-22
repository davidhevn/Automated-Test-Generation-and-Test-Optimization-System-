# Hướng Dẫn Triển Khai AutoTestOpt Trọn Gói Lên Render.com (100% Miễn Phí)

Tài liệu hướng dẫn triển khai hệ thống **AutoTestOpt (Group 5 / Topic 5)** lên nền tảng đám mây **Render.com** theo gói **Free Tier (0đ)** bằng công nghệ Docker.

---

## 1. Tổng Quan Kiến Trúc Triển Khai

* **Loại dịch vụ:** Docker Web Service (Render Free Instance - 512MB RAM, shared CPU).
* **Cơ chế đóng gói:** `Dockerfile` (Python 3.12-slim) chứa trọn gói:
  * Backend FastAPI REST API (`/api/...`)
  * Kênh truyền thời gian thực WebSocket (`/ws/execute`)
  * Giao diện người dùng Web Workbench SPA (`/`)
  * Các engine sinh kiểm thử (Combinatorial, AI Synthesizer, AST Guard) và tối ưu hóa Risk TCP.
* **Cơ sở dữ liệu:** SQLite WAL chế độ bền vững (hoặc có thể kết nối sang Neon Postgres nếu cần).
* **Khu vực máy chủ (Region):** `Singapore` (độ trễ thấp nhất cho người dùng tại Việt Nam).
* **Tên miền:** Cấp miễn phí chứng chỉ bảo mật HTTPS: `https://<ten-app>.onrender.com`.

---

## 2. Các Bước Triển Khai (Chỉ Mất 3 Phút)

### Cách 1: Triển khai 1-Click bằng Render Blueprint (Khuyên Dùng)

Dự án đã có sẵn file cấu hình chuẩn `render.yaml` trong mã nguồn.

1. Truy cập [https://render.com](https://render.com) và bấm **Sign in** bằng tài khoản **GitHub**.
2. Trên thanh điều hướng Render, chọn **Blueprints** $\rightarrow$ bấm nút **New Blueprint Instance**.
3. Kết nối với kho mã nguồn: `https://github.com/davidhevn/Automated-Test-Generation-and-Test-Optimization-System-.git` (hoặc chọn repo từ danh sách GitHub của bạn).
4. Render sẽ tự động đọc file `render.yaml`:
   * **Service Name:** `autotestopt-system`
   * **Runtime:** `Docker`
   * **Region:** `Singapore`
   * **Plan:** `Free`
5. Bấm **Apply** $\rightarrow$ Render sẽ tự động kéo Dockerfile, build container và khởi chạy.
6. Sau khoảng 2-3 phút, Render sẽ cấp cho bạn một đường link HTTPS trực tiếp (ví dụ: `https://autotestopt-system.onrender.com`).

---

### Cách 2: Tạo Thủ Công (Manual Web Service)

Nếu không dùng Blueprint, bạn có thể tạo thủ công rất dễ dàng:

1. Đăng nhập vào Render Dashboard $\rightarrow$ bấm nút **New +** ở góc phải $\rightarrow$ chọn **Web Service**.
2. Chọn **Build and deploy from a Git repository** $\rightarrow$ chọn repository `Automated-Test-Generation-and-Test-Optimization-System-`.
3. Điền các thông số:
   * **Name:** `autotestopt-workbench` (hoặc tên tuỳ chọn).
   * **Region:** `Singapore (Southeast Asia)`.
   * **Branch:** `main`.
   * **Runtime:** `Docker`.
   * **Instance Type:** `Free`.
4. Mở rộng phần **Advanced** (hoặc cấu hình **Environment Variables**):
   * `LLM_PROVIDER`: `mock` (hoặc `gemini` nếu có API Key).
   * `APP_ENV`: `production`.
   * `DATABASE_URL`: `sqlite:////app/data/autotestopt.db`.
5. Bấm **Create Web Service**.

---

## 3. Kiểm Tra & Nghiệm Thu Sau Khi Triển Khai

1. **Kiểm tra API Health:**
   Truy cập `https://<ten-app>.onrender.com/api/health`
   Kết quả trả về:
   ```json
   {
     "status": "ok",
     "version": "0.1.0"
   }
   ```
2. **Kiểm tra Giao diện Web Workbench:**
   Truy cập `https://<ten-app>.onrender.com/`
   * Xem 4 thẻ KPI Dashboard.
   * Xem biểu đồ Code Coverage và đường cong APFD.
   * Vào tab **Spec** thử bấm **Generate Tests**.
   * Vào tab **Review** thử duyệt ca kiểm thử HITL.
   * Vào tab **Execute** thử chạy phân hạng theo chiến lược Risk-based.

---

## 4. Mẹo Hay: Giữ Cho Server Miễn Phí Luôn "Thức" (Anti Spin-Down)

> [!TIP]
> Gói Free Tier của Render sẽ tự động tạm dừng (spin down / sleep) container nếu sau **15 phút** không có ai truy cập. Khi có người truy cập lại, server sẽ mất khoảng 30 - 45 giây để khởi động lại.
>
> **Cách giữ server luôn phản hồi ngay lập tức khi thầy Hải bấm vào link:**
> 1. Đăng ký tài khoản miễn phí tại [UptimeRobot.com](https://uptimerobot.com).
> 2. Tạo một Monitor mới:
>    * **Monitor Type:** `HTTP(s)`
>    * **Friendly Name:** `AutoTestOpt KeepAlive`
>    * **URL (or IP):** `https://<ten-app>.onrender.com/api/health`
>    * **Monitoring Interval:** `5 minutes` (hoặc `10 minutes`).
> 3. *Kết quả:* UptimeRobot sẽ tự động gửi request "đánh thức" nhẹ mỗi 5-10 phút. Server Render của bạn sẽ luôn trong trạng thái **thức 24/7**, tốc độ mở trang dưới 1 giây!
