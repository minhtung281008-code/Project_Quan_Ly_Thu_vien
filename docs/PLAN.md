# Kế Hoạch Xây Dựng Website Quản Lý Thư Viện — LibraFlow V2

## 1. Mục tiêu & Kiến trúc tổng thể
Xây dựng website Quản lý Thư viện hoàn chỉnh với **2 cổng phân quyền** (Thủ thư/Admin & Bạn đọc), giao diện hiện đại, tách biệt Frontend và Backend chuyên nghiệp:

- **Backend (`backend/`)**: **Python 3.13 + FastAPI + Pydantic + SQLite** (`sqlite3` chuẩn)
  - Lưu trữ quan hệ chuẩn xác cho `accounts`, `books`, `members`, `loans`, kèm tính năng **xuất/đồng bộ `.txt` & `.dat`** để minh họa bài tập khi cần.
  - Xác thực `PBKDF2-SHA256` + Cookie/JWT phân quyền rõ ràng (`librarian` và `reader`).
- **Frontend (`frontend/`)**: **Next.js (App Router) + TypeScript + Tailwind CSS + Lucide Icons + Recharts**
  - Áp dụng Design System từ `ui-ux-pro-max` (Light mode, `Plus Jakarta Sans`, responsive Mobile/Tablet/Desktop, không dùng emoji làm icon).
- **Hạ tầng Dev (`docker-compose.yml`)**: Chạy đồng thời `backend` (`:8000`) và `frontend` (`:3000`) bằng 1 lệnh, kèm GitHub Actions CI.

---

## 2. Phân quyền & Chức năng chi tiết

### A. Cổng Bạn đọc (`/`, `/portal`)
- Đăng nhập / Đăng ký tài khoản bạn đọc (tự động liên kết hồ sơ bạn đọc).
- **Tra cứu kho sách**: Tìm kiếm theo tên, tác giả, mã, thể loại; lọc sách còn bản khả dụng; sắp xếp theo tên/năm xuất bản.
- **Đặt mượn sách**: Gửi yêu cầu đặt mượn sách còn bản (trạng thái `pending` chờ thủ thư duyệt).
- **Phiếu mượn cá nhân**: Theo dõi sách đang mượn, hạn trả, tiền phạt dự kiến, lịch sử đã trả và nút gửi **gia hạn** (+7 ngày).

### B. Cổng Thủ thư / Admin (`/admin`)
- **Dashboard Tổng quan**:
  - 4 thẻ KPI: Tổng đầu sách & bản khả dụng, Tổng bạn đọc hoạt động, Phiếu đang mượn / Quá hạn, Tổng tiền phạt đã thu & dự kiến.
  - **Biểu đồ trực quan (Recharts)**: Biểu đồ lượt mượn/trả theo ngày/tháng và phân bố sách theo thể loại.
- **Quản lý Sách**: Thêm, xem, sửa, xóa mềm, tìm kiếm, sắp xếp, **Thùng rác & Khôi phục** (chặn xóa mềm sách đang có phiếu chưa trả).
- **Quản lý Bạn đọc (Module riêng)**: Thêm, xem, sửa, xóa mềm, khôi phục, xem **lịch sử mượn** chi tiết của từng bạn đọc.
- **Quản lý Mượn / Trả / Gia hạn / Phạt**:
  - Duyệt hoặc từ chối yêu cầu đặt mượn từ bạn đọc.
  - Tạo phiếu mượn trực tiếp (giới hạn tối đa 3 phiếu đang mở/bạn đọc, hạn 14 ngày).
  - **Gia hạn phiếu mượn** (+7 ngày, tối đa 1 lần khi chưa quá hạn).
  - **Trả sách** & tự động tính phạt quá hạn (`5.000đ / ngày trễ`).
  - Lọc nhanh: `Chờ duyệt`, `Đang mượn`, `Quá hạn`, `Đã trả`.
- **Xuất báo cáo & Sao lưu**: Xuất file **CSV** (danh mục sách, phiếu quá hạn, thống kê phạt) và xuất snapshot `.txt` / `.dat`.

---

## 3. Phân công cho 3 thành viên (Tùng, Minh, Khiêm — cả 3 phụ trách BE)

| Thành viên | Vai trò | Mảng phụ trách chính |
|---|---|---|
| **Tùng** | Backend — Core & Sách | SQLite schema, API Quản lý Sách (CRUD, tìm kiếm, sắp xếp), Xóa mềm & Thùng rác/Khôi phục Sách, Docker & README |
| **Minh** | Backend — Mượn/Trả & Báo cáo | API Mượn/Trả/Gia hạn/Tính phạt, Thống kê Dashboard, Export CSV & snapshot `.txt`/`.dat` |
| **Khiêm** | Backend — Auth & Bạn đọc | Đăng ký/Đăng nhập, phân quyền (`librarian`/`reader`), API Quản lý Bạn đọc (CRUD, xóa mềm/khôi phục, lịch sử mượn) & API Đặt mượn cổng Bạn đọc |

*(Phần Frontend Next.js + Tailwind CSS kết nối chung vào các nhóm API trên và được hỗ trợ dựng đồng bộ theo Design System.)*

---

## 4. Lộ trình triển khai theo 5 Phase

1. **Phase 1 — Nền tảng Backend + Frontend + Auth RBAC**
   - Khởi tạo `backend/` (FastAPI + SQLite + Auth `librarian`/`reader` + seed data mẫu) và `frontend/` (Next.js + TypeScript + Tailwind + Design Tokens).
   - Hoàn thiện trang Đăng nhập / Đăng ký và bảo vệ route theo vai trò.
2. **Phase 2 — Module Sách & Bạn đọc (CRUD + Xóa mềm/Khôi phục)**
   - Backend APIs + Frontend UI cho Quản lý Sách, Quản lý Bạn đọc (riêng biệt) và Thùng rác/Khôi phục.
3. **Phase 3 — Luồng Mượn / Trả / Gia hạn & Cổng Bạn đọc**
   - Cổng Bạn đọc tra cứu + đặt mượn + xem lịch sử/gia hạn; Thủ thư duyệt yêu cầu + tạo phiếu + trả sách tính phạt.
4. **Phase 4 — Biểu đồ Dashboard, Xuất CSV & Backup `.txt`/`.dat`**
   - Tích hợp biểu đồ Recharts, xuất báo cáo CSV và snapshot `.txt`/`.dat`.
5. **Phase 5 — Kiểm thử, Docker Compose & Đồng bộ GitHub**
   - Viết đầy đủ `unittest` (Backend APIs + DB), `npm run build` / lint (Frontend), cấu hình `docker-compose.yml`, push lên `main` và cập nhật trạng thái lên GitHub Project #2.
