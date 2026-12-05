# Test cases

Điền người kiểm thử, ngày và kết quả sau khi chạy test. Không ghi “Pass” trước khi có bằng chứng.

| ID | Bước kiểm thử | Kết quả mong đợi | Người kiểm thử | Ngày | Kết quả |
|---|---|---|---|---|---|
| TC-001 | Chạy `python -m unittest discover -s tests -v` | Các test tự động hoàn tất thành công |  |  |  |
| TC-002 | Chạy `python -m compileall .` | Không có lỗi cú pháp Python |  |  |  |
| TC-003 | Đổi thư mục làm việc rồi kiểm tra các đường dẫn trong `config.py` | Đường dẫn vẫn trỏ về `library-management/data/` |  |  |  |
| TC-004 | Nhập một hàng dữ liệu có trường chứa dấu `|` | Dữ liệu bị từ chối, không bị tách sai hoặc báo lưu thành công |  |  |  |
| TC-005 | Chọn một mục menu chưa được triển khai | Hiển thị thông báo rõ và quay lại menu |  |  |  |
| TC-006 | Đăng nhập bằng thông tin sai (sau Task 4) | Báo thất bại và cho nhập lại |  |  |  |
| TC-007 | Đăng nhập demo rồi đăng xuất (sau Task 4) | Mở menu chính rồi quay lại đăng nhập |  |  |  |

## Ghi chú lỗi

| Test ID | Mô tả lỗi | Cách tái hiện | Mức độ | Trạng thái |
|---|---|---|---|---|
|  |  |  |  |  |
