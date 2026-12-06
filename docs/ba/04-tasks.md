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
