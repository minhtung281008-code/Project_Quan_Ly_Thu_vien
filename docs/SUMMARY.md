# Tổng Kết Dự Án — LibraFlow

## 1. Kết quả đạt được
- Xây dựng hoàn chỉnh website **LibraFlow** bằng **Python FastAPI** + **HTML/CSS/JS** hiện đại.
- Đáp ứng đầy đủ nghiệp vụ: Đăng nhập/đăng xuất (PBKDF2-SHA256 + HMAC session cookie), CRUD Sách, Xóa mềm & Thùng rác/Khôi phục, Tìm kiếm & Sắp xếp, Mượn/Trả sách & Tính phạt quá hạn (5.000đ/ngày sau 14 ngày), Thống kê Dashboard.
- Minh họa lưu trữ bền vững trên cả file văn bản UTF-8 (`data/books.txt`, `data/accounts.txt`) và file nhị phân (`data/loans.dat`).
- Đóng gói chạy nhanh bằng `Dockerfile` & `docker-compose.yml`, kèm CI `.github/workflows/tests.yml`.

## 2. Kiểm thử
- Chạy `python -m unittest discover -s tests -v`: 3/3 test suite (auth guard, book CRUD/search/sort/soft-delete, borrow/return/overdue fine/file persistence) đều pass.
