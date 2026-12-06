# Quản Lý Thư Viện (Python) — Hướng Dẫn Cài Đặt & Chạy Dự Án

Chương trình Console quản lý sách, bạn đọc và mượn/trả sách. Bài project nhóm môn lập trình (3 thành viên, 4 tuần), viết bằng Python.

> **Trạng thái:** đang phát triển. Các bước chạy ở mục 3 và 4 dùng được sau khi hoàn thành Task 4 (đăng nhập và khung menu). Các file `.py` được tạo dần theo bảng task trong `docs/ba/04-tasks.md`.

## Cấu trúc thư mục

```text
Project_Quan_Ly_Thu_vien/
├── main.py          # đăng nhập + menu chính
├── config.py        # hằng số: hạn mượn, mức phạt, đường dẫn file dữ liệu
├── models.py        # Book, Member, Loan, Account, AppState
├── ui.py            # hàm nhập/in dùng chung
├── auth.py          # băm mật khẩu, kiểm tra đăng nhập
├── services/        # nghiệp vụ (không input/print): books.py, members.py, loans.py
├── storage/         # đọc/ghi file: text_io.py, books_file.py, members_file.py, accounts_file.py, loans_file.py
├── menus/           # menu từng mảng: books_menu.py, members_menu.py, loans_menu.py
├── data/            # accounts.txt, books.txt, members.txt (văn bản) và loans.dat (nhị phân)
├── tests/           # test_<tên module>.py
└── docs/
    ├── ba/          # tài liệu nghiệp vụ, đặc tả & bảng chia task
    ├── diagrams/    # sơ đồ kiến trúc và vòng đời
    └── IDEA_CHECKLIST.md   # checklist duyệt ý tưởng gửi người phụ trách
```

---

## 1. Phần mềm cần cài sẵn

| Công cụ | Phiên bản tối thiểu | Kiểm tra trên Terminal |
|---|---|---|
| **Git** | Mới nhất | `git --version` |
| **Python** | **3.10** trở lên | `python --version` (Windows có thể dùng `py --version`) |
| **VS Code** | Tùy chọn | Mở thư mục repo bằng `code .` |

Không cần cơ sở dữ liệu, Docker hay cài thêm thư viện: dự án chỉ dùng thư viện chuẩn của Python.

---

## 2. Clone Repo

```bash
git clone https://github.com/minhtung281008-code/Project_Quan_Ly_Thu_vien.git
cd Project_Quan_Ly_Thu_vien
```

---

## 3. Chạy chương trình

Đứng ở **thư mục gốc** của repo (nơi có `main.py`):

```bash
python main.py
```

- Lần đầu chạy, nếu chưa có `data/accounts.txt`, chương trình tự tạo file với tài khoản mẫu **`admin` / `admin123`**.
- Chữ tiếng Việt bị lỗi font trên Windows: chạy trong **Windows Terminal** hoặc đặt biến môi trường `PYTHONUTF8=1` (PowerShell: `$env:PYTHONUTF8=1`).

## 4. Chạy test

```bash
python -m unittest discover -s tests -v
```

Dòng cuối mong đợi là `OK`. Không merge code khi test còn báo FAIL.

---

## 5. Kiểm tra nhanh sau khi chạy

1. Đăng nhập `admin` / `admin123` → vào menu chính (1 Quản lý sách, 2 Quản lý bạn đọc, 3 Mượn/trả sách, 4 Quá hạn và tiền phạt, 0 Đăng xuất).
2. Thêm một sách → thoát chương trình → chạy lại → sách vẫn còn.
3. Xóa mềm sách đó → sách biến khỏi danh sách thường, xuất hiện trong danh sách đã xóa → khôi phục được.
4. Mượn một sách cho một bạn đọc → số bản còn lại giảm 1; trả sách → tăng 1; trả trễ hạn → chương trình in tiền phạt.

---

## 6. Quy trình làm việc cho thành viên

Trước khi code, đọc kỹ các tài liệu trong `docs/ba/`:
1. [01-brief.md](docs/ba/01-brief.md) — Mục tiêu & phạm vi MVP
2. [02-flows.md](docs/ba/02-flows.md) — Luồng nghiệp vụ, quy tắc & màn hình menu
3. [03-spec.md](docs/ba/03-spec.md) — Đặc tả dữ liệu, hàm & tiêu chí nghiệm thu
4. [04-tasks.md](docs/ba/04-tasks.md) — Bảng phân công task theo tuần

**Khi bắt đầu một task (ví dụ Task 5) — luôn tách nhánh từ `main` mới nhất:**
```bash
git checkout main
git pull origin main
git checkout -b feature/task05-books-crud
```
Viết test trước (thấy FAIL) → viết code → test chạy OK → `git push origin feature/task05-books-crud` → tạo Pull Request vào **`main`**. Một thành viên khác review (A xem của B, B xem của C, C xem của A) rồi mới merge. **Không push thẳng vào `main`.**

---

## 7. Quy ước cấu trúc & code

**Phân tầng:** `menus/` (nhập/in) → `services/` (nghiệp vụ) → `storage/` (đọc/ghi file).
- Hàm trong `services/` **không** gọi `input()` hay `print()`. Nhờ vậy sau này gắn thêm giao diện web mà không phải viết lại nghiệp vụ.
- Lỗi dữ liệu: `raise ValueError('Thông báo tiếng Việt')`; menu bắt lỗi và in ra.
- Mã bản ghi: sách `B001`, bạn đọc `M001`, phiếu mượn `L001`. Mã **không bao giờ được dùng lại**, kể cả mã của bản ghi đã xóa mềm.
- Xóa mềm: `is_deleted` = 0 (đang hoạt động) hoặc 1 (đã xóa). Danh sách thường, tìm kiếm và sắp xếp mặc định **ẩn** bản ghi đã xóa.
- File `.txt`: mỗi dòng một bản ghi, các trường ngăn bằng dấu gạch đứng `|`, nên **không cho nhập ký tự `|`** vào dữ liệu.
- Lưu file **sau mỗi thay đổi**. Mọi hằng số (hạn mượn, mức phạt, đường dẫn) chỉ khai báo trong `config.py`.
- Đặt tên: `snake_case` cho hàm và biến, `PascalCase` cho lớp. Commit theo dạng `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`.

---

## 8. Lỗi thường gặp

- **`python` không được nhận diện:** cài Python 3.10+ và tick "Add Python to PATH" khi cài; trên Windows thử `py main.py`.
- **`ModuleNotFoundError: No module named 'services'`:** chạy lệnh từ **thư mục gốc** của repo, không phải từ bên trong thư mục `services/`.
- **Cảnh báo `books.txt dòng N: ...`:** dòng N sai định dạng (thiếu trường hoặc số không hợp lệ) nên bị bỏ qua. Mở file và sửa dòng đó.
- **Có file `.bak` trong `data/`:** chương trình phát hiện file dữ liệu hỏng và sao lưu lại trước khi tạo file mới. Mở file `.bak` để cứu dữ liệu.
- **Quên mật khẩu admin:** xóa file `data/accounts.txt`; lần chạy sau chương trình tạo lại tài khoản `admin` / `admin123`.
