# Kế Hoạch Chia Task & Tiến Độ — Quản Lý Thư Viện (`docs/ba/04-tasks.md`)

## 1. Giả định Đội ngũ & Thời gian (Team & Timeline Assumptions)

| Thành viên | Họ tên | GitHub | Mảng phụ trách |
|---|---|---|---|
| A | (điền) | (điền) | Sách |
| B | (điền) | (điền) | Bạn đọc, tài khoản, đăng nhập, menu chính |
| C | (điền) | (điền) | Mượn/trả, quá hạn, tiền phạt, file `.dat` |

- **4 tuần**, hạn dự kiến **02/01/2027** (cần xác nhận ngày thật):
  - Tuần 1: 07–13/12/2026
  - Tuần 2: 14–20/12/2026
  - Tuần 3: 21–27/12/2026
  - Tuần 4: 28/12/2026–03/01/2027
- **Cách làm:** viết test, chạy thấy FAIL, viết code, chạy thấy PASS, commit. Làm trên nhánh `feature/taskNN-ten-task`, Pull Request vào `main`, review chéo A xem của B, B xem của C, C xem của A.
- Chi tiết từng Task (tên hàm, tham số, test mẫu) sẽ được ghi trong issue tương ứng trên GitHub Project. Chữ ký hàm cũng có sẵn ở `03-spec.md`.
- Mỗi người tự viết code và test phần của mình, và phải giải thích được khi demo.

## 2. Mục tiêu Theo Tuần (Milestone Plan)

| Tuần | Mục tiêu cuối tuần |
|---|---|
| 1 | Repo có cấu trúc, đã gửi duyệt ý tưởng; `models.py`, `ui.py`, `text_io.py` xong; đăng nhập và khung menu chạy được. |
| 2 | CRUD, xóa mềm, khôi phục cho sách và bạn đọc (trong bộ nhớ); logic mượn/trả và tiền phạt có test. |
| 3 | Tìm kiếm, sắp xếp; lưu và đọc `.txt` và `.dat`; mở lại chương trình không mất dữ liệu. **Họp cổng.** |
| 4 | Quá hạn và thống kê; tích hợp; chạy hết bảng test; README, tóm tắt, demo. Web (tùy chọn) chỉ khi qua cổng. |

## 3. Bảng Phân Công Chi Tiết (Task Breakdown)

### Tuần 1
| Task | Người | Nội dung | Tệp chính | Xong khi |
|---|---|---|---|---|
| 1 | Cả nhóm | Khởi tạo repo, cấu trúc thư mục, `config.py`, gửi checklist duyệt ý tưởng | `config.py`, `docs/IDEA_CHECKLIST.md` | `import config` chạy được; đã gửi và ghi phản hồi |
| 2 | Cả nhóm (A dẫn) | `models.py`, `AppState`, hàm nhập/in dùng chung | `models.py`, `ui.py`, `tests/test_models.py`, `tests/test_ui.py` | Test OK |
| 3 | C | Đọc/ghi file văn bản dùng chung, sao lưu file hỏng | `storage/text_io.py` | Test OK |
| 4 | B | Đăng nhập, đăng xuất, tài khoản mẫu, khung menu chính | `auth.py`, `storage/accounts_file.py`, `main.py` | Test OK; chạy thử `python main.py` đúng |

### Tuần 2
| Task | Người | Nội dung | Tệp chính | Xong khi |
|---|---|---|---|---|
| 5 | A | Sách: CRUD, xóa mềm, khôi phục | `services/books.py`, `menus/books_menu.py` | Test OK; thử tay với dữ liệu sai |
| 6 | B | Bạn đọc: CRUD, xóa mềm, khôi phục | `services/members.py`, `menus/members_menu.py` | Test OK; thử tay |
| 7 | C | Mượn/trả sách và tiền phạt | `services/loans.py`, `menus/loans_menu.py` | Test OK; thử tay mượn rồi trả |

### Tuần 3
| Task | Người | Nội dung | Tệp chính | Xong khi |
|---|---|---|---|---|
| 8 | A | Sách: tìm kiếm, sắp xếp | `services/books.py` | Test OK |
| 9 | A | Sách: lưu và đọc `books.txt` | `storage/books_file.py` | Lưu rồi đọc lại giữ `is_deleted` |
| 10 | B | Bạn đọc: tìm kiếm, sắp xếp | `services/members.py` | Test OK |
| 11 | B | Bạn đọc: lưu và đọc `members.txt` | `storage/members_file.py` | Lưu rồi đọc lại giữ `is_deleted` |
| 12 | C | Phiếu mượn: lưu và đọc `loans.dat` | `storage/loans_file.py` | Giữ ngày tháng; file hỏng được sao lưu `.bak` |

### Tuần 4
| Task | Người | Nội dung | Tệp chính | Xong khi |
|---|---|---|---|---|
| 13 | C | Quá hạn, tổng tiền phạt, top sách mượn nhiều | `services/loans.py`, `menus/loans_menu.py` | Test OK; menu 4 chạy đúng |
| 14 | Cả nhóm | Tích hợp, dữ liệu mẫu, bảng test thủ công | `data/`, `docs/TEST_CASES.md` | Chạy hết bảng test; `unittest` OK |
| 15 | Cả nhóm | README đầy đủ, bản tóm tắt, kịch bản demo | `README.md`, `docs/SUMMARY.md`, `docs/DEMO.md` | Đã tập demo một lần, hỏi chéo nhau |
| 16 | Cả nhóm (tùy chọn) | Giao diện web mỏng bằng Flask | (kế hoạch riêng) | Chỉ làm nếu qua cổng; không được làm trễ Task 13 đến 15 |

## 4. Critical Path & Lưu ý Song song (Parallelization)

- **Task 2 là đường găng của tuần 1:** `models.py` và `ui.py` phải xong sớm để cả nhóm dùng.
- **Đầu tuần 2:** A và B đẩy `find_book` và `find_member` (kèm test) lên `main` trong hai ngày đầu để Task 7 của C dùng. Trong lúc chờ, C viết test và các hàm không phụ thuộc (`calc_fine`, `next_loan_id`).
- **Tuần 3:** Task 9, 11, 12 (lưu file) độc lập giữa ba người, làm song song.
- **Tránh xung đột khi gộp code:** mỗi người sửa file riêng của mình. File dùng chung (`main.py`, `models.py`, `ui.py`, `config.py`) chỉ sửa qua Pull Request nhỏ và báo cả nhóm.

## 5. Cổng cuối tuần 3 và điều kiện hoàn thành

### Cổng cuối tuần 3
Chỉ làm Task 16 (web) khi cả ba điều sau đều đúng:
- Task 1 đến 12 đã được gộp vào nhánh main.
- Bộ test chạy xong và báo OK.
- Chạy thử toàn bộ menu không bị văng lỗi.

### Điều kiện hoàn thành trước khi nộp
- Đăng nhập, đăng xuất, CRUD, xóa mềm, khôi phục, tìm kiếm, sắp xếp chạy đúng cho sách và bạn đọc.
- Đóng và mở lại chương trình: dữ liệu và trạng thái xóa mềm không đổi.
- Mượn, trả, quá hạn, tiền phạt chạy đúng; các tình huống lỗi ở mục 3 của 02-flows.md đều được xử lý.
- Mọi dòng trong docs/TEST_CASES.md đã chạy và ghi kết quả.
- README có cách chạy, tài khoản demo, định dạng file và giải thích file văn bản, file nhị phân.
- docs/SUMMARY.md có kiến thức mới, khó khăn, đóng góp từng người và mục Dùng AI ghi trung thực.
- Mỗi thành viên giải thích được code của mình và trả lời được câu hỏi về phần của người khác.
