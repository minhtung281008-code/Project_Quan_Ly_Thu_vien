# Luồng nghiệp vụ

## Đăng nhập và thoát

1. Khi khởi động, ứng dụng đọc `data/accounts.txt`. Nếu tệp chưa tồn tại thì tạo tài khoản demo đã hash; nếu tệp có nhưng không có bản ghi hợp lệ thì hiển thị cảnh báo và cho phép thoát, không tự ghi đè.
2. Người dùng nhập tên đăng nhập và mật khẩu. Sai thông tin thì báo lỗi chung, không tiết lộ tài khoản có tồn tại hay không, rồi cho nhập lại.
3. Chọn `0` ở màn hình đăng nhập để kết thúc chương trình.
4. Đăng nhập thành công thì mở menu chính.
5. Chọn `0` tại menu chính để đăng xuất và quay lại màn hình đăng nhập.

## Menu chính dự kiến

| Lựa chọn | Luồng | Trạng thái nền tảng |
|---|---|---|
| 1 | Quản lý sách | Chưa triển khai |
| 2 | Quản lý bạn đọc | Chưa triển khai |
| 3 | Mượn / trả sách | Chưa triển khai |
| 4 | Quá hạn / thống kê | Chưa triển khai |
| 0 | Đăng xuất | Thuộc Task 4 |

Trong lúc tính năng chưa được xây dựng, chọn 1–4 phải hiển thị rõ “chưa triển khai” và quay về menu; không được làm chương trình treo hoặc báo nghiệp vụ thành công.

## Luồng sách và bạn đọc dự kiến

1. Chọn danh sách, thêm, cập nhật, tìm kiếm hoặc xóa mềm.
2. Kiểm tra dữ liệu và ID trước khi thay đổi trạng thái.
3. Lưu thành công rồi mới thông báo kết quả.
4. ID của bản ghi đã xóa mềm vẫn được xem là đã dùng; khôi phục không được tạo xung đột.

## Luồng mượn và trả dự kiến

1. Mượn khi sách và bạn đọc tồn tại, đang hoạt động, còn bản có thể mượn và bạn đọc chưa vượt quá 3 lượt mượn đang mở.
2. Hạn trả bằng ngày mượn cộng 14 ngày.
3. Trả sách một lần; từ chối trả lại phiếu đã đóng.
4. Tính phí 1.000 đồng cho mỗi ngày quá hạn theo ngày trả, hoặc ngày hiện tại nếu chưa trả.

Các luồng nghiệp vụ sau Task 4 là kế hoạch, không phải chức năng hiện đã chạy.
