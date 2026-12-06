# Quy Ước Cấu Trúc Code — Backend (Python FastAPI) & Frontend (Next.js TypeScript)

## 1. Quy ước Python Backend (`backend/`)

### Cấu trúc thư mục chuẩn
```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py            # Khởi tạo FastAPI, CORS, đăng ký routers
│   ├── config.py          # Đọc biến môi trường (.env) và hằng số nghiệp vụ
│   ├── db.py              # Kết nối SQLite (context manager, PRAGMA foreign_keys)
│   ├── schemas/           # Pydantic models (Request/Response DTO)
│   │   ├── auth.py
│   │   ├── book.py
│   │   ├── member.py
│   │   └── loan.py
│   ├── services/          # Business logic thuần Python (tách khỏi HTTP)
│   │   ├── auth_service.py
│   │   ├── book_service.py
│   │   ├── member_service.py
│   │   ├── loan_service.py
│   │   └── report_service.py
│   └── routers/           # FastAPI APIRouter (nhận request, gọi service, trả HTTP)
│       ├── auth.py
│       ├── books.py
│       ├── members.py
│       ├── loans.py
│       └── stats.py
├── tests/                 # Unit & API tests (unittest)
├── init_db.py             # Khởi tạo bảng & dữ liệu mẫu
├── requirements.txt
└── .env.example
```

### Quy tắc viết code Python
- **Naming**:
  - File & module: `snake_case` (`book_service.py`).
  - Class & Pydantic schema: `PascalCase` (`BookCreate`, `LoanResponse`).
  - Hàm & biến: `snake_case` (`borrow_book`, `overdue_days`).
  - Hằng số: `UPPER_SNAKE_CASE` (`LOAN_DAYS = 14`).
- **Type hints bắt buộc**: Mọi hàm trong `services/` và `routers/` phải khai báo đầy đủ kiểu tham số và kiểu trả về (`-> BookOut`).
- **Tách tầng rõ ràng**:
  - `routers/` chỉ validate request, kiểm tra quyền (`Depends(require_librarian)` / `Depends(require_user)`), gọi `services/` và map lỗi sang `HTTPException`.
  - `services/` không import `FastAPI` hay `HTTPException`, chỉ raise `ValueError` (400) hoặc `LookupError` (404) để dễ viết unit test.
- **SQLite an toàn**: Luôn dùng tham số `?` (`conn.execute("SELECT * FROM books WHERE book_id = ?", (book_id,))`), tuyệt đối không nối chuỗi SQL.

---

## 2. Quy ước Frontend (Next.js + TypeScript + Tailwind CSS) (`frontend/`)

### Cấu trúc thư mục chuẩn
```text
frontend/
├── src/
│   ├── app/               # App Router pages
│   │   ├── layout.tsx     # Font Plus Jakarta Sans, metadata, ToastProvider
│   │   ├── page.tsx       # Trang chủ / Cổng Bạn đọc (tra cứu & đặt mượn)
│   │   ├── login/         # Đăng nhập / Đăng ký
│   │   ├── my-loans/      # Lịch sử mượn cá nhân của Bạn đọc
│   │   └── admin/         # Cổng Thủ thư (Dashboard, Books, Members, Loans, Trash)
│   ├── components/        # UI components tái sử dụng
│   │   ├── ui/            # Button, Modal, Badge, Table, Input
│   │   ├── charts/        # Biểu đồ Recharts cho Dashboard
│   │   └── layout/        # Navbar, Sidebar
│   ├── lib/
│   │   ├── api.ts         # Fetch wrapper tập trung (tự gắn credentials, parse lỗi)
│   │   └── format.ts      # Format tiền VND, ngày tháng dd/mm/yyyy
│   └── types/             # TypeScript interfaces khớp 100% với Backend schemas
│       └── library.ts
├── .env.example
├── package.json
└── tsconfig.json
```

### Quy tắc viết code TypeScript / React
- **Strict TypeScript**: Bật `"strict": true` trong `tsconfig.json`, **không dùng `any`**.
- **Naming**:
  - Component file & tên Component: `PascalCase` (`BookTable.tsx`, `BorrowModal.tsx`).
  - Hook & helper: `camelCase` (`useAuth`, `formatVnd`).
  - Type / Interface: `PascalCase` (`BookRecord`, `LoanStatus`).
- **UI/UX & Accessibility (`ui-ux-pro-max`)**:
  - Dùng **Lucide SVG icons**, **không dùng emoji làm icon**.
  - Mọi button có `cursor-pointer`, vùng bấm tối thiểu `44×44px` trên mobile, label gắn với input qua `htmlFor`.
  - Không hardcode URL API trong component — luôn đọc `process.env.NEXT_PUBLIC_API_URL` qua `src/lib/api.ts`.
