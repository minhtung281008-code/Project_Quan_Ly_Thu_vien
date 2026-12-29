# LibraFlow — Website Quản Lý Thư Viện (FastAPI + Next.js)

Hệ thống Quản lý Thư viện gồm **Cổng Bạn đọc** (tra cứu, đặt mượn, theo dõi lịch sử) và **Cổng Thủ thư/Admin** (Dashboard biểu đồ, Quản lý Sách, Bạn đọc, Mượn/Trả/Gia hạn/Phạt, Thùng rác/Khôi phục, Xuất CSV & `.txt`/`.dat`).

## Cấu trúc thư mục

```text
Project_Quan_Ly_Thu_vien/
├── backend/                 # Python 3.13 + FastAPI + SQLite
│   ├── init_db.py           # Script khởi tạo SQLite DB & dữ liệu mẫu
│   └── .env.example         # Mẫu biến môi trường Backend
├── frontend/                # Next.js (App Router) + TypeScript + Tailwind CSS
│   └── .env.example         # Mẫu biến môi trường Frontend
├── scripts/
│   └── healthcheck.py       # Script kiểm tra DB, Backend, Frontend khi đang chạy
├── docs/
│   ├── PLAN.md              # Kế hoạch 5 Phase
│   ├── TASK_ASSIGNMENT.md   # Phân công 3 thành viên (Tùng, Minh, Khiêm — 3 BE)
│   ├── CODING_CONVENTIONS.md# Quy ước cấu trúc code Python BE & Next.js FE
│   ├── API_SPEC.md          # Hợp đồng REST API
│   └── TROUBLESHOOTING.md   # Các lỗi thường gặp & giải pháp mẫu
├── .github/workflows/ci.yml # CI tự động kiểm tra BE & FE
└── AGENTS.md                # Quy ước làm việc trên repo
```

---

## 1. Công cụ cần cài sẵn
- **Python**: `3.10+` (`python --version`)
- **Node.js**: `20+` kèm `npm` (`node -v`, `npm -v`)
- **Docker** *(tùy chọn)*: nếu chạy bằng `docker compose`

---

## 2. Thiết lập biến môi trường (`.env`)

1. Copy file cấu hình Backend:
   ```powershell
   Copy-Item backend\.env.example backend\.env
   ```
2. Copy file cấu hình Frontend:
   ```powershell
   Copy-Item frontend\.env.example frontend\.env.local
   ```
*(Tuyệt đối không commit `.env` hoặc `.env.local` lên GitHub.)*

---

## 3. Khởi tạo Database SQLite

```bash
python backend/init_db.py
```
Lệnh này tự tạo `data/library.db` gồm 7 bảng (`accounts`, `email_otps`, `otp_rate_limits`, `auth_rate_limits`, `books`, `members`, `loans`) và 43 môn học ngành Khoa học dữ liệu ứng dụng (ĐH FPT) mẫu.

---

## 4. Kiểm tra trong khi chạy (`healthcheck.py`)

Sau khi bật Backend (`:8000`) và Frontend (`:3000`), chạy lệnh:
```bash
python scripts/healthcheck.py
```
Script sẽ kiểm tra đủ 3 thành phần: SQLite DB, Backend `/api/health`, và Frontend `:3000`.

---

## 5. Tài liệu tham khảo nhanh
- Kế hoạch tổng thể: [docs/PLAN.md](docs/PLAN.md)
- Phân công nhóm 3 BE: [docs/TASK_ASSIGNMENT.md](docs/TASK_ASSIGNMENT.md)
- Quy ước code BE & FE: [docs/CODING_CONVENTIONS.md](docs/CODING_CONVENTIONS.md)
- Hợp đồng API: [docs/API_SPEC.md](docs/API_SPEC.md)
- Xử lý lỗi thường gặp: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
