# Bản Tóm Tắt Dự Án (Project Brief): Quản Lý Thư Viện bằng Python

## 1. Mục tiêu & Hạn chót (Goal & Deadline)

- **Mục tiêu:** xây chương trình Console bằng Python giúp thủ thư quản lý sách, bạn đọc và việc mượn/trả, đáp ứng đủ các chức năng bắt buộc của tài liệu "Yêu cầu chung" (đề tài Quản lý thư viện).
- **Mục tiêu học tập:** tự học Python từ nền tảng, rèn tư duy giải quyết vấn đề và làm việc nhóm. Ba thành viên đều trực tiếp viết code và giải thích được phần của mình.
- **Hạn chót:** 4 tuần kể từ 05/12/2026, dự kiến **02/01/2027** (nhóm cần xác nhận ngày thật với người phụ trách).
- **Thế nào là xong:** chạy đủ MVP ở mục 3, qua bảng test thủ công, có README, dữ liệu mẫu, bảng phân công, kịch bản demo và bản tóm tắt (kèm mục "Dùng AI" ghi trung thực).

## 2. Người dùng & Vai trò (Users & Roles)

| Vai trò | Mô tả | Quyền |
|---|---|---|
| **Thủ thư** | Người duy nhất đăng nhập chương trình. | Toàn bộ chức năng quản lý. |
| Bạn đọc | Chỉ là dữ liệu được quản lý, không đăng nhập. | Không có. |
| Người phụ trách môn | Duyệt ý tưởng, chấm bài, hỏi bất kỳ thành viên nào về code. | Nằm ngoài chương trình. |

## 3. Phạm vi triển khai — Trong phạm vi (In-Scope MVP)

1. **Đăng nhập / đăng xuất** bằng username và password (mật khẩu lưu dạng băm SHA-256).
2. **CRUD** cho Sách và Bạn đọc, có kiểm tra dữ liệu nhập (rỗng, sai kiểu, trùng mã, không tìm thấy).
3. **Xóa mềm và khôi phục** (`is_deleted` 0/1), ẩn bản ghi đã xóa khỏi danh sách thường, tìm kiếm, sắp xếp; có màn hình xem danh sách đã xóa.
4. **Tìm kiếm:** sách theo mã/tên/tác giả; bạn đọc theo mã/tên.
5. **Sắp xếp** tăng dần/giảm dần: sách theo tên/năm/số bản còn; bạn đọc theo tên/mã.
6. **Đọc/ghi file:** `.txt` cho tài khoản, sách, bạn đọc; `.dat` (nhị phân, pickle) cho phiếu mượn. Mở lại chương trình vẫn giữ dữ liệu và trạng thái xóa mềm.
7. **Chức năng đặc trưng 1 — Mượn/trả sách:** hạn trả 14 ngày, tối đa 3 phiếu chưa trả mỗi bạn đọc, lịch sử mượn.
8. **Chức năng đặc trưng 2 — Quá hạn và tiền phạt:** liệt kê phiếu quá hạn, tiền phạt 1.000đ mỗi ngày mỗi cuốn, thống kê đơn giản.
9. **Sản phẩm nộp:** mã nguồn, README, file dữ liệu mẫu, bảng phân công, kịch bản demo, bản tóm tắt.

## 4. Ngoài phạm vi — Tạm cắt để giữ tiến độ (Out-of-Scope)

- Nhiều vai trò người dùng, bạn đọc tự đăng nhập hay tự đăng ký.
- Cơ sở dữ liệu SQL, thanh toán, gửi email hoặc tin nhắn nhắc hạn, đưa chương trình lên mạng.
- Tìm kiếm bỏ dấu tiếng Việt (chỉ làm nếu còn thời gian).
- **Giao diện web** (Flask): chỉ làm ở tuần 4 nếu MVP đã chạy đủ và qua kiểm thử (xem `04-tasks.md`, mục "Cổng cuối tuần 3"). Không được làm trễ MVP.

## 5. Ràng buộc, Giả định & Rủi ro (Constraints, Assumptions & Open Risks)

### Ràng buộc
- Chạy trên **Console** với menu chính lặp đến khi chọn thoát; giao diện đồ họa không bắt buộc.
- Python 3.10+, chỉ dùng thư viện chuẩn.
- Mỗi đối tượng là một lớp (`dataclass`), nhiều đối tượng lưu trong `list`; chia hàm rõ trách nhiệm, không dồn logic vào `main()`.
- Danh sách chức năng phải được người phụ trách đồng ý trước khi lập trình.
- Phần "con trỏ" của yêu cầu gốc (ngôn ngữ C) được thay bằng việc hiểu biến tham chiếu và kiểu khả biến/bất biến trong Python.

### Giả định
- Cả ba thành viên mới học Python, thời gian làm khoảng 4 tuần.
- Một thủ thư dùng một máy tại một thời điểm, nên không cần xử lý nhiều người ghi dữ liệu cùng lúc.
- Ngày hôm nay lấy từ đồng hồ máy.

### Rủi ro
| Rủi ro | Cách giảm |
|---|---|
| Một người viết gần hết code | Chia theo mảng chức năng, mỗi pull request có người khác review, mỗi người tự viết test của mình. |
| Mất dữ liệu hoặc mất trạng thái xóa mềm khi mở lại | Lưu sau mỗi thay đổi, test "lưu rồi đọc lại", ghi file qua file tạm. |
| File dữ liệu hỏng hoặc thiếu | Sao lưu `.bak`, bỏ qua dòng hỏng và báo số dòng. |
| Web làm dở khiến MVP trễ | Chỉ làm web sau cổng cuối tuần 3. |
| Người phụ trách yêu cầu đổi chức năng đặc trưng | Gửi checklist ngay tuần 1 (`docs/IDEA_CHECKLIST.md`), sửa trước khi lập trình. |

## 6. Tiêu chí chấm & cách đáp ứng

| Tiêu chí | Cách đáp ứng |
|---|---|
| Tinh thần tự học | Ghi chép mỗi tuần đã học gì; bản tóm tắt nêu kiến thức mới và khó khăn. |
| Hiểu và vận dụng | Mỗi người giải thích được code của mình và khác biệt file văn bản/nhị phân; hỏi chéo trước demo. |
| Hoàn thiện chức năng | Đủ MVP mục 3 và chạy hết bảng test. |
| Chất lượng mã nguồn | Tên rõ, chia hàm và file theo phân tầng, review chéo. |
| Kiểm thử và xử lý lỗi | Test tự động cho `services/` và `storage/`, bảng test thủ công. |
| Khả năng hợp tác | GitHub Project có người phụ trách từng việc, commit và pull request của từng người. |
| Trình bày sản phẩm | Kịch bản demo viết sẵn, tập trước một lần. |
| Sự tiến bộ | Ghi nhận trong bản tóm tắt. |
