# Libra — Quản lý thư viện bằng Python

Libra là dự án học tập xây dựng ứng dụng quản lý thư viện chạy trên Console bằng Python. Nền tảng đăng nhập, tài khoản và menu đã có; các nghiệp vụ sách, bạn đọc, mượn-trả và báo cáo vẫn đang ở roadmap. Phiên bản Flask ban đầu được giữ lại trong Git commit `5d0c6af`.

## Trạng thái hiện tại

- Dự án dùng Python 3.10+ và thư viện chuẩn, không dùng Flask, cơ sở dữ liệu hoặc dịch vụ mạng.
- Có cấu hình, model, helper Console, lưu trữ văn bản an toàn, tài khoản PBKDF2, đăng nhập/đăng xuất và menu chính.
- Các lựa chọn sách, bạn đọc, mượn-trả và báo cáo hiện chỉ báo “chưa triển khai”; không coi chúng là chức năng đã hoàn tất.
- Nhánh `main` là repository cục bộ; hiện chưa cấu hình remote hoặc đẩy mã lên dịch vụ bên ngoài.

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

Lần chạy đầu tiên tạo tài khoản demo trong `data/accounts.txt` nếu tệp đó chưa có. Menu nghiệp vụ đang là stub và sẽ hiển thị thông báo “chưa triển khai”.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
python -m compileall .
```

GitHub Actions kiểm tra với Python 3.10 và 3.13. CI sẽ chạy khi repository được kết nối với GitHub; hiện tại repository chỉ nằm trên máy cục bộ.

## Dữ liệu

Các đường dẫn được tính từ thư mục dự án, không phụ thuộc thư mục terminal hiện tại:

- `data/books.txt`: `book_id|title|author|category|year|total|available|is_deleted`
- `data/members.txt`: `member_id|name|contact|is_deleted`
- `data/accounts.txt`: `username|password_hash`
- `data/loans.dat`: dự kiến lưu danh sách `Loan` dạng pickle cục bộ; phần lưu trữ phiếu mượn chưa triển khai.

Tệp văn bản dùng UTF-8 và dấu `|`. Helper lưu trữ từ chối trường có `|` hoặc xuống dòng, ghi qua tệp tạm cùng thư mục rồi thay thế nguyên tử. Tệp `data/library.txt` là dữ liệu của phiên bản Flask cũ; `data/library.dat` là pickle cũ. Console không đọc hoặc ghi hai tệp cũ này. Không mở pickle không đáng tin cậy.

Các hằng nghiệp vụ trong `config.py`: `LOAN_DAYS = 14`, `MAX_ACTIVE_LOANS = 3`, `FINE_PER_DAY = 1000`.

## Tài khoản demo

Lần chạy đầu tiên khi `data/accounts.txt` chưa tồn tại sẽ tạo tài khoản cục bộ `admin` / `admin123`. Mật khẩu lưu dưới dạng `pbkdf2_sha256$iterations$salt_hex$digest_hex` với PBKDF2-HMAC-SHA256, salt ngẫu nhiên và ít nhất 600.000 vòng; mật khẩu thuần không được ghi vào tệp. Đây chỉ là thông tin demo cho bài tập, không phải xác thực production. Tệp tài khoản được bỏ qua khỏi Git. Nếu tệp đã tồn tại nhưng không có tài khoản hợp lệ, ứng dụng báo lỗi và không tự ghi đè.

## Quy trình nhóm

- Tham khảo roadmap 15 task và nhãn vai trò tạm A/B/C tại [TASKS.md](docs/TASKS.md); các nhãn này không đại diện cho tên thành viên đã xác nhận.
- Không làm trực tiếp trên `main` khi bắt đầu cộng tác nhóm: tạo nhánh `feature/<ten-ngan>` hoặc `fix/<ten-ngan>`, kiểm thử, rồi mở pull request để review.
- Repository hiện chưa có remote. Chỉ cấu hình remote/push sau khi nhóm thống nhất và được cho phép.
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
