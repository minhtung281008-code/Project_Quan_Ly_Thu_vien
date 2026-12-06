# LibraFlow — Website Quản lý Thư viện (Python FastAPI)

Ứng dụng web quản lý thư viện tiếng Việt xây dựng bằng **Python FastAPI** (Backend + lưu trữ `.txt` & `.dat`) và **HTML/CSS/JS** (Frontend Dashboard).

## Phân công 3 thành viên (Nhóm sinh viên năm nhất)

| Thành viên | Vai trò | Module phụ trách |
|---|---|---|
| **Tùng** | Backend Lead | `app/be_book_storage.py`, `app/be_auth.py`, `app/be_books.py`, `data/accounts.txt`, `data/books.txt` |
| **Minh** | Backend Feature & Data | `app/be_loan_storage.py`, `app/be_book_query.py`, `app/be_loans.py`, `data/loans.dat` |
| **Khiêm** | Frontend UI/UX | `static/index.html`, `static/styles.css`, `static/app.js` |

## Cài đặt & Chạy ứng dụng

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Mở trình duyệt tại `http://127.0.0.1:8000`.

### Tài khoản demo
- `admin` / `123456`
- `thuthu` / `123456`

*(Mật khẩu được lưu dưới dạng hash `PBKDF2-SHA256` kèm salt ngẫu nhiên trong `data/accounts.txt`.)*

## Định dạng dữ liệu bền vững
- `data/books.txt`: tệp văn bản UTF-8, mỗi sách 1 dòng phân cách bằng `|` (`book_id|title|author|category|year|total|available|is_deleted`).
- `data/loans.dat`: tệp nhị phân lưu danh sách phiếu mượn bằng `pickle` cục bộ.
- `data/accounts.txt`: tệp văn bản UTF-8 lưu `username|password_hash|full_name`.

## Kiểm thử tự động

```bash
python -m unittest discover -s tests -v
python -m compileall app tests
```
