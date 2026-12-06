# Libra — Quản lý thư viện bằng Python

> GitHub repository: [Project_Quan_Ly_Thu_vien](https://github.com/minhtung281008-code/Project_Quan_Ly_Thu_vien)

Libra là dự án học tập xây dựng ứng dụng quản lý thư viện chạy trên Console bằng Python. Ứng dụng đã triển khai đầy đủ xác thực tài khoản, lưu trữ dữ liệu cục bộ, quản lý sách, bạn đọc, mượn/trả sách, tính phí quá hạn và thống kê báo cáo. Phiên bản Flask ban đầu được giữ lại trong Git commit `5d0c6af`.

## Trạng thái hiện tại

- Dự án dùng Python 3.10+ và thư viện chuẩn, không dùng Flask, cơ sở dữ liệu hoặc dịch vụ mạng.
- Đã hoàn thiện cấu hình, model, helper Console, lưu trữ văn bản an toàn, tài khoản PBKDF2, đăng nhập/đăng xuất và menu chính.
- Đã triển khai đầy đủ các menu nghiệp vụ: quản lý sách (thêm, sửa, tìm kiếm, sắp xếp, xóa mềm, khôi phục), quản lý bạn đọc (thêm, sửa, tìm kiếm, xóa mềm, khôi phục), mượn/trả sách (giới hạn 3 lượt mở, hạn trả 14 ngày, phí quá hạn 1.000 VNĐ/ngày) và báo cáo quá hạn/thống kê.
- Mã nguồn được quản lý trên nhánh `main` của repository GitHub ở trên.

## Cấu trúc đích

```text
library-management/
├── .github/workflows/tests.yml
├── config.py
├── main.py
├── models.py
├── ui.py
├── auth.py
├── data/
│   ├── books.txt
│   ├── members.txt
│   ├── accounts.txt
│   └── loans.dat
├── docs/
│   ├── PROJECT_BRIEF.md
│   ├── FLOWS.md
│   ├── DATA_CONTRACTS.md
│   ├── TASKS.md
│   ├── IDEA_CHECKLIST.md
│   ├── TEST_CASES.md
│   ├── DEMO.md
│   └── SUMMARY_TEMPLATE.md
├── menus/
│   ├── books_menu.py
│   ├── members_menu.py
│   ├── loans_menu.py
│   └── reports_menu.py
├── storage/
│   ├── text_io.py
│   └── accounts_file.py
└── tests/
```

## Yêu cầu và cài đặt

- Python 3.10 trở lên.
- Không cần cài package bên thứ ba.

Tạo môi trường ảo tùy chọn:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Chạy chương trình:

```powershell
python main.py
```

Lần chạy đầu tiên tạo tài khoản demo trong `data/accounts.txt` nếu tệp đó chưa có. Sau khi đăng nhập, bạn có thể thao tác trực tiếp trên 4 menu nghiệp vụ (Quản lý sách, Quản lý bạn đọc, Mượn và trả sách, Quá hạn và thống kê).

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
python -m compileall .
```

GitHub Actions kiểm tra với Python 3.10 và 3.13 trên mỗi lần push hoặc pull request.

## Dữ liệu

Các đường dẫn được tính từ thư mục dự án, không phụ thuộc thư mục terminal hiện tại:

- `data/books.txt`: `book_id|title|author|category|year|total|available|is_deleted`
- `data/members.txt`: `member_id|name|contact|is_deleted`
- `data/accounts.txt`: `username|password_hash`
- `data/loans.dat`: lưu danh sách `Loan` dạng pickle cục bộ (tự động sao lưu `.bak` nếu tệp bị hỏng).

Tệp văn bản dùng UTF-8 và dấu `|`. Helper lưu trữ từ chối trường có `|` hoặc xuống dòng, ghi qua tệp tạm cùng thư mục rồi thay thế nguyên tử. Tệp `data/library.txt` là dữ liệu của phiên bản Flask cũ; `data/library.dat` là pickle cũ. Console không đọc hoặc ghi hai tệp cũ này. Không mở pickle không đáng tin cậy.

Các hằng nghiệp vụ trong `config.py`: `LOAN_DAYS = 14`, `MAX_ACTIVE_LOANS = 3`, `FINE_PER_DAY = 1000`.

## Tài khoản demo

Lần chạy đầu tiên khi `data/accounts.txt` chưa tồn tại sẽ tạo tài khoản cục bộ `admin` / `admin123`. Mật khẩu lưu dưới dạng `pbkdf2_sha256$iterations$salt_hex$digest_hex` với PBKDF2-HMAC-SHA256, salt ngẫu nhiên và ít nhất 600.000 vòng; mật khẩu thuần không được ghi vào tệp. Đây chỉ là thông tin demo cho bài tập, không phải xác thực production. Tệp tài khoản được bỏ qua khỏi Git. Nếu tệp đã tồn tại nhưng không có tài khoản hợp lệ, ứng dụng báo lỗi và không tự ghi đè.

## Quy trình nhóm

- Tham khảo roadmap 15 task và nhãn vai trò tạm A/B/C tại [TASKS.md](docs/TASKS.md); các nhãn này không đại diện cho tên thành viên đã xác nhận.
- Không làm trực tiếp trên `main` khi bắt đầu cộng tác nhóm: tạo nhánh `feature/<ten-ngan>` hoặc `fix/<ten-ngan>`, kiểm thử, rồi mở pull request để review.
- Remote chính là repository GitHub ở trên; nhánh chính là `main`.
- Ghi quyết định, kiểm thử và trạng thái thật; không đánh dấu chức năng hoàn tất nếu chưa có implementation và bằng chứng kiểm thử.

## Tài liệu

- [Tổng quan dự án](docs/PROJECT_BRIEF.md)
- [Luồng nghiệp vụ](docs/FLOWS.md)
- [Hợp đồng dữ liệu](docs/DATA_CONTRACTS.md)
- [Roadmap và phân vai](docs/TASKS.md)
- [Checklist duyệt ý tưởng](docs/IDEA_CHECKLIST.md)
- [Mẫu test case](docs/TEST_CASES.md)
- [Kịch bản demo](docs/DEMO.md)
- [Mẫu tổng kết](docs/SUMMARY_TEMPLATE.md)
- [Mẫu phân công nhóm](docs/team-assignment-template.md)
- [Thiết kế Console](docs/superpowers/specs/2026-12-06-library-console-main-design.md)
- [Kế hoạch nền tảng](docs/superpowers/plans/2026-12-06-library-console-main.md)
