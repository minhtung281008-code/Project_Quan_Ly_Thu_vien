# Checklist Duyệt Ý Tưởng — Quản Lý Thư Viện bằng Python

Gửi người phụ trách trước khi lập trình (theo mục "Checklist duyệt ý tưởng" của tài liệu "Yêu cầu chung").

| # | Mục cần duyệt | Nội dung của nhóm |
|---|---|---|
| 1 | Vấn đề cần giải quyết và người sử dụng | Thủ thư cần quản lý sách, bạn đọc và việc mượn/trả bằng chương trình thay cho sổ tay. |
| 2 | Dữ liệu chính và cấu trúc dự kiến | Sách (Book), Bạn đọc (Member), Phiếu mượn (Loan), Tài khoản (Account). Chi tiết ở `docs/ba/03-spec.md`, Phần A. |
| 3 | Login/Logout, CRUD, xóa mềm, khôi phục | Đăng nhập bằng username/password; CRUD cho sách và bạn đọc; trường `is_deleted` (0/1) và màn hình khôi phục. Xem US-01 đến US-03. |
| 4 | Tiêu chí tìm kiếm và sắp xếp | Sách: tìm theo mã/tên/tác giả, sắp xếp theo tên/năm/số bản còn. Bạn đọc: tìm theo mã/tên, sắp xếp theo tên/mã. Có tăng dần và giảm dần. |
| 5 | Phương án đọc/ghi `.txt` và `.dat` | `.txt` cho tài khoản, sách, bạn đọc (mỗi dòng một bản ghi, ngăn bằng dấu gạch đứng). `.dat` cho phiếu mượn (pickle). |
| 6 | Hai chức năng đặc trưng | (1) Mượn/trả sách. (2) Quá hạn, tiền phạt và thống kê đơn giản. |
| 7 | Phân công ban đầu cho 3 thành viên | A: sách. B: bạn đọc và đăng nhập. C: mượn/trả và quá hạn. Tuần 1 cả nhóm cùng dựng bộ khung. |

## Ghi chú

- Ngôn ngữ: Python (thay cho C trong bản gốc của tài liệu), chạy trên Console.
- Nếu hoàn thành MVP sớm, nhóm dự kiến thêm một giao diện web mỏng ở tuần 4. Phần này không nằm trong MVP.
- Điểm cần hỏi người phụ trách: phần "con trỏ" của yêu cầu gốc được thay bằng việc hiểu biến tham chiếu và kiểu khả biến/bất biến của Python. Có được chấp nhận không?

## Phản hồi của người phụ trách

- Ngày gửi: (điền khi gửi)
- Phản hồi: (điền)
- Thay đổi cần làm: (điền)
