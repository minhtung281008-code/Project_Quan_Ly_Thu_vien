# Hướng Dẫn Chạy & Kịch Bản Demo 5 Phút — Thư Viện Số (LibraFlow V2)

Tài liệu này hướng dẫn khởi chạy hệ thống **Thư Viện Số** (Backend FastAPI + SQLite, Frontend Next.js + Tailwind CSS theo thiết kế Stitch) và **kịch bản thuyết trình 5 phút** chia rõ từng chặng cho nhóm 3 thành viên (**Tùng**, **Khiêm**, **Minh**).

- **Bản trực tuyến (Production Vercel)**: https://project-quan-ly-thu-vien.vercel.app
- **Trang hỗ trợ thuyết trình tích hợp (chỉ dành cho Thủ thư `librarian`, có đồng hồ 5:00 & checklist mở nhanh)**: https://project-quan-ly-thu-vien.vercel.app/demo

---

## 1. Khởi chạy nhanh

### Cách A — Docker Compose (Khuyến nghị)
```bash
docker compose up --build
```
- Frontend: http://localhost:3000 (Trang Demo 5 phút: http://localhost:3000/demo)
- Backend API & Swagger UI: http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### Cách B — Chạy thủ công trên máy
```bash
# Backend
python -m pip install -r backend/requirements.txt
python backend/init_db.py
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

# Frontend (terminal thứ 2)
cd frontend && npm install && npm run dev
```

### Kiểm thử tự động
```bash
python -m compileall backend
python -m unittest discover -s backend/tests -v
```

---

## 2. Tài khoản demo chuẩn bị sẵn (`backend/init_db.py`)

> Lưu ý: Không hiển thị mật khẩu demo trên giao diện đăng nhập.

| Vai trò | Tên đăng nhập | Mật khẩu | Ghi chú |
|---|---|---|---|
| Thủ thư (`librarian`) | `admin` | `123456` | Thủ thư Tùng — toàn quyền quản trị |
| Thủ thư (`librarian`) | `minh` | `123456` | Thủ thư Minh |
| Thủ thư (`librarian`) | `khiem` | `123456` | Thủ thư Khiêm |
| Độc giả (`reader`) | `docgia1` | `123456` | Nguyễn Hoàng Nam — mã thẻ `DG001` |

---

## 3. Kịch Bản Demo 5 Phút (Chia theo 3 thành viên)

> **Mẹo trình bày:** Mở sẵn tab `/demo` ở màn hình phụ hoặc bấm trực tiếp các nút **Mở trang** trong `/demo` kèm đồng hồ đếm ngược 5:00.

| Thời gian | Người trình bày | Màn hình | Nội dung thao tác trực tiếp |
|---|---|---|---|
| **0:00 – 0:45** | **Tùng** *(BE Core & Sách)* | `/` | Giới thiệu kiến trúc Next.js + FastAPI + SQLite. Thao tác tìm kiếm theo tên/tác giả, lọc thể loại, lọc *Còn sách* và sắp xếp theo năm xuất bản. |
| **0:45 – 1:35** | **Khiêm** *(BE Auth & Độc giả)* | `/login`, `/`, `/my-loans` | Giới thiệu Đăng ký Bạn đọc 2 bước có **xác thực OTP 6 số qua Gmail** & Đăng nhập bằng **Gmail hoặc OTP**. Đăng nhập `docgia1` → bấm **Đặt mượn** 1 đầu sách → kiểm tra phiếu ở `/my-loans`. |
| **1:35 – 2:30** | **Tùng** *(BE Core & Sách)* | `/admin/books`, `/admin/trash` | Đăng nhập `admin` → Thêm sách mới (thử trùng mã `PFP191` để thấy chặn lỗi `400`). Xóa mềm 1 sách chưa có phiếu → vào **Thùng rác** → **Khôi phục**. Thử xóa sách đang có phiếu `active` để minh họa cơ chế bảo vệ toàn vẹn dữ liệu. |
| **2:30 – 3:15** | **Khiêm** *(BE Auth & Độc giả)* | `/admin/members` | Quản lý hồ sơ Độc giả (thêm/sửa/xóa mềm/khôi phục), bấm mở ngăn kéo **Lịch sử mượn trả** của từng độc giả. |
| **3:15 – 4:15** | **Minh** *(BE Mượn/Trả & Báo cáo)* | `/admin/loans` | **Duyệt** phiếu đang chờ của `docgia1` → bấm **Gia hạn (+7 ngày)**. Bấm **Chấm dứt / Trả sớm** (chọn ngày trả trước hạn → hệ thống báo *Trả sớm X ngày · 0 đ phạt*, đóng phiếu và hoàn `+1` bản vào kho ngay). Tạo 1 phiếu có ngày mượn lùi 20 ngày → bấm **Trả sách** để minh họa tính phạt quá hạn `5.000 đ/ngày`. |
| **4:15 – 5:00** | **Minh** *(BE Mượn/Trả & Báo cáo)* | `/admin` | Trình bày 4 thẻ KPI, bảng lưu hành gần đây, danh sách quá hạn & chờ nhận, biểu đồ **Recharts**, rồi bấm **Xuất báo cáo ngày (CSV)** và **Snapshot `.txt`/`.dat`**. |

---

## 4. Câu hỏi phản biện hay gặp (Q&A)
1. **Quyền chấm dứt hạn mượn sớm hoạt động thế nào?**
   Thủ thư có thể kết thúc phiếu mượn bất kỳ lúc nào trước hạn khi độc giả trả sớm (`POST /api/loans/{loan_id}/return` kèm `return_date`). Backend kiểm tra `return_date >= borrow_date`, tính `fine = max(0, (return_date - due_date).days) * 5000` (bằng `0` nếu trả sớm), cập nhật trạng thái `returned` và cộng `+1` bản khả dụng vào `books`.
2. **Tại sao có cả SQLite lẫn `.txt` / `.dat`?**
   SQLite đảm bảo tính toàn vẹn quan hệ (foreign key, tìm kiếm/lọc/thống kê nhanh cho web); chức năng Snapshot xuất đồng bộ `data/books.txt` (UTF-8) và `data/loans.dat` (pickle cục bộ) phục vụ kiểm chứng yêu cầu đọc/ghi file.
3. **Cấu hình gửi OTP Gmail thật?**
   Điền `SMTP_USER` và `SMTP_PASSWORD` (App Password 16 ký tự từ Google Account) trong `backend/.env` hoặc Vercel Environment Variables.
