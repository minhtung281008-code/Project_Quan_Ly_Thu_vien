# Spec: LibraFlow — Website Quản lý Thư viện (FastAPI + HTML/CSS/JS)

## Objective
Xây dựng website **LibraFlow** (tiếng Việt) quản lý thư viện bằng **Python FastAPI** (Backend REST API + lưu trữ tệp `.txt` & `.dat`) kết hợp **HTML/CSS/JS** hiện đại (Frontend Dashboard theo `ui-ux-pro-max`). Dự án được tổ chức rõ ràng theo 3 mảng công việc của nhóm 3 sinh viên năm nhất (Tùng - BE, Minh - BE, Khiêm - FE).

## Commands
- **Cài đặt:** `python -m pip install -r requirements.txt`
- **Chạy server:** `python -m uvicorn app.main:app --reload --port 8000`
- **Chạy kiểm thử:** `python -m unittest discover -s tests -v`
- **Kiểm tra cú pháp:** `python -m compileall app tests`

## Project Structure
```text
app/
├── __init__.py
├── config.py           # Đường dẫn data/ & hằng số nghiệp vụ (hạn trả 14 ngày, phạt 5.000đ/ngày)
├── models.py           # Pydantic schemas cho API & validate đầu vào
├── be_book_storage.py  # [Tùng] Đọc/ghi UTF-8 data/books.txt & data/accounts.txt (PBKDF2)
├── be_auth.py          # [Tùng] Đăng nhập/đăng xuất & cookie session ký HMAC
├── be_books.py         # [Tùng] CRUD Sách (thêm, xem, sửa, kiểm tra trùng mã)
├── be_loan_storage.py  # [Minh] Đọc/ghi nhị phân data/loans.dat (pickle cục bộ) & seed data
├── be_book_query.py    # [Minh] Xóa mềm, thùng rác, khôi phục, tìm kiếm & sắp xếp
├── be_loans.py         # [Minh] Mượn/trả sách, tính phạt trả trễ & thống kê
└── main.py             # FastAPI app, REST API & phục vụ static/
static/                 # [Khiêm] Giao diện Web Dashboard (HTML/CSS/JS)
├── index.html
├── styles.css
└── app.js
data/                   # Tự động tạo dữ liệu mẫu nếu chưa có
├── accounts.txt        # username|password_hash
├── books.txt           # book_id|title|author|category|year|total|available|is_deleted
└── loans.dat           # Danh sách phiếu mượn (pickle nhị phân)
tests/                  # Unit & API integration tests (unittest + TestClient)
```

## Testing Strategy
- Dùng `unittest` + `fastapi.testclient.TestClient` kiểm thử:
  1. Đăng nhập/đăng xuất, bảo vệ API khi chưa đăng nhập (`401`).
  2. Lưu/đọc `books.txt` (UTF-8, phân cách `|`, atomic write) và `loans.dat` (pickle nhị phân).
  3. CRUD sách, chặn trùng mã sách, validate dữ liệu trống/năm/số lượng.
  4. Xóa mềm, thùng rác, khôi phục, tìm kiếm & sắp xếp chỉ trên sách đang hoạt động; chặn xóa mềm sách đang có phiếu chưa trả.
  5. Mượn/trả sách, cập nhật `available`, tính phạt quá hạn, chống trả lại phiếu đã đóng.

## Boundaries
- **Always do:** Validate input qua Pydantic + trim chuỗi, atomic write cho file dữ liệu, chạy full `unittest` trước khi commit.
- **Never do:** Lưu mật khẩu thuần, dùng `|`/CR/LF trong trường `.txt`, nhận file `.dat` upload từ ngoài, dùng emoji làm icon UI.
