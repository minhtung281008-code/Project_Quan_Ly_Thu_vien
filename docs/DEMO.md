# Hướng Dẫn Chạy & Kịch Bản Demo — LibraFlow V2

Tài liệu này hướng dẫn khởi chạy hệ thống **LibraFlow V2** (Backend FastAPI + SQLite trên cổng `8000`, Frontend Next.js trên cổng `3000`) và kịch bản demo đầy đủ theo từng phân hệ.

---

## 1. Khởi chạy nhanh bằng Docker Compose (Khuyến nghị)

```bash
docker compose up --build
```

Sau khi container khởi động xong:
- **Frontend (Cổng Bạn đọc & Thủ thư)**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Swagger UI (OpenAPI Docs)**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

Dừng hệ thống:
```bash
docker compose down
```

---

## 2. Khởi chạy thủ công (Local Development)

### A. Backend (Python 3.13 + FastAPI)
```bash
# 1. Cài đặt thư viện
pip install -r backend/requirements.txt

# 2. Tạo file cấu hình môi trường (tuỳ chọn — có mặc định an toàn)
cp backend/.env.example backend/.env

# 3. Khởi tạo SQLite database & dữ liệu mẫu
python backend/init_db.py

# 4. Chạy API server
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

### B. Frontend (Next.js + TypeScript + Tailwind CSS)
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

---

## 3. Kiểm thử tự động (Backend)

```bash
python -m compileall backend
python -m unittest discover -s backend/tests -v
```

---

## 4. Tài khoản mẫu sau khi chạy `init_db.py`

> Lưu ý: Các thông tin sau chỉ dùng để demo cục bộ, không hiển thị trên giao diện đăng nhập.

| Vai trò | Tên đăng nhập | Mật khẩu | Ghi chú |
|---|---|---|---|
| Thủ thư (`librarian`) | `admin` | `123456` | Thủ thư Tùng — toàn quyền quản trị |
| Thủ thư (`librarian`) | `minh` | `123456` | Thủ thư Minh |
| Thủ thư (`librarian`) | `khiem` | `123456` | Thủ thư Khiêm |
| Bạn đọc (`reader`) | `docgia1` | `123456` | Liên kết hồ sơ `DG001` |

---

## 5. Kịch bản Demo 5 phút

1. **Kiểm tra hệ thống & Swagger UI**:
   - Mở `GET http://localhost:8000/api/health` → xác nhận `status: "ok"`, `database: "connected"`.
   - Mở `http://localhost:8000/docs` để xem danh sách endpoint theo `docs/API_SPEC.md`.
2. **Tra cứu kho sách (Public / Bạn đọc — `/`)**:
   - Tìm kiếm theo từ khóa (`Python`, `Clean Code`), lọc theo thể loại (`Công nghệ thông tin`), lọc sách còn bản khả dụng (`only_available=true`), sắp xếp theo năm xuất bản.
3. **Quản lý Sách & Thùng rác (Thủ thư — `/admin/books`, `/admin/trash`)**:
   - Đăng nhập tài khoản thủ thư.
   - Thêm sách mới (thử nhập trùng `book_id` để thấy hệ thống chặn với lỗi `400`).
   - Cập nhật thông tin sách và số lượng bản.
   - Xóa mềm sách chưa có phiếu mượn → kiểm tra trong **Thùng rác** (`GET /api/books?deleted=true`) → **Khôi phục** về kho chính.
   - Thử xóa mềm sách đang có phiếu `active` → hệ thống từ chối để bảo toàn toàn vẹn dữ liệu.
4. **Luồng Mượn / Trả / Gia hạn & Thống kê**:
   - Bạn đọc gửi yêu cầu đặt mượn → Thủ thư duyệt → Gia hạn (+7 ngày) → Trả sách & tính phạt quá hạn (`5.000đ/ngày`).
   - Xem KPI & biểu đồ tại `/admin`, xuất báo cáo CSV và snapshot `.txt`/`.dat`.
