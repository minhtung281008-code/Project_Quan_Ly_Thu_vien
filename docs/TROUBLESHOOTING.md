# Các Lỗi Thường Gặp & Giải Pháp Mẫu (Troubleshooting)

## 1. Lỗi cổng đã bị chiếm (`WinError 10048` / `EADDRINUSE`)
- **Triệu chứng**: Khi chạy `uvicorn` báo `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`.
- **Giải pháp**:
  - Đổi cổng chạy Backend sang `8001`:
    ```bash
    python -m uvicorn app.main:app --reload --port 8001
    ```
  - Cập nhật lại `NEXT_PUBLIC_API_URL=http://127.0.0.1:8001` trong `frontend/.env.local`.

## 2. Lỗi `pip.exe` bị Windows Application Control chặn
- **Triệu chứng**: Gõ `pip install ...` báo `Program 'pip.exe' failed to run: An Application Control policy has blocked this file`.
- **Giải pháp**: Dùng Python gọi trực tiếp module `pip`:
  ```powershell
  python -m pip install -r backend/requirements.txt
  ```

## 3. Lỗi CORS hoặc Cookie không được gửi từ Next.js sang FastAPI
- **Triệu chứng**: Frontend (`localhost:3000`) gọi `/api/auth/login` trả `200`, nhưng gọi tiếp `/api/auth/me` bị `401 Unauthorized`.
- **Giải pháp**:
  1. Ở Backend (`backend/.env`): đảm bảo `CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000` và bật `allow_credentials=True` trong `CORSMiddleware`.
  2. Ở Frontend (`frontend/src/lib/api.ts`): mọi `fetch(...)` phải truyền `credentials: "include"`.
  3. Dùng đồng nhất `localhost` hoặc `127.0.0.1` cho cả FE và BE khi test cookie.

## 4. Lỗi chưa có bảng trong SQLite (`sqlite3.OperationalError: no such table: books`)
- **Triệu chứng**: Chạy Backend lần đầu hoặc xóa file `data/library.db` gây lỗi thiếu bảng.
- **Giải pháp**: Chạy lại script khởi tạo database:
  ```bash
  python backend/init_db.py
  ```

## 5. Lỗi giao diện ẩn `[hidden]` không có tác dụng trong CSS
- **Triệu chứng**: Element có thuộc tính `hidden` nhưng vẫn hiển thị do class CSS có `display: flex` hoặc `display: grid`.
- **Giải pháp**: Trong Tailwind dùng `hidden` class hoặc thêm rule global:
  ```css
  [hidden] { display: none !important; }
  ```

## 6. Kiểm tra nhanh toàn hệ thống
Chạy script kiểm tra trong lúc Backend & Frontend đang bật:
```bash
python scripts/healthcheck.py
```

## 7. Không nhận được email OTP / `503` khi gửi mã
- **Triệu chứng**: bấm "Gửi mã" báo `Máy chủ chưa cấu hình gửi email` hoặc `Không thể gửi email OTP`.
- **Giải pháp**:
  1. Bật **Xác minh 2 bước** cho tài khoản Google, tạo **Mật khẩu ứng dụng** tại https://myaccount.google.com/apppasswords.
  2. Điền `SMTP_USER` (Gmail) và `SMTP_PASSWORD` (App Password, không dùng mật khẩu Gmail thật) vào `backend/.env`; khởi động lại Backend.
  3. Khi chưa cấu hình SMTP ở môi trường phát triển, mã OTP được in ra console Backend dưới dạng `[DEV OTP] ...`.
  4. Trên Vercel: thêm `SMTP_USER`, `SMTP_PASSWORD`, `APP_ENV=production` trong **Project Settings → Environment Variables** của project Backend rồi deploy lại.
