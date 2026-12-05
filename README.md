# Libra — Quản lý thư viện

Ứng dụng web quản lý thư viện nhỏ, xây dựng bằng Python, Flask và giao diện HTML/CSS render phía máy chủ. Các thao tác nghiệp vụ và kiểm tra dữ liệu được thực hiện ở phía Python.

## Yêu cầu

- Python 3.10 trở lên
- pip

## Cài đặt và chạy

Mở terminal tại thư mục `library-management`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Sau khi Flask khởi động, mở <http://127.0.0.1:5000>. Đây là máy chủ phát triển; chỉ dùng cho học tập và chạy cục bộ, không đưa trực tiếp lên Internet.

## Tài khoản demo

- Tên đăng nhập: `admin`
- Mật khẩu: `library123`

Có thể thay thông tin đăng nhập và khóa session qua biến môi trường `LIBRARY_ADMIN_USERNAME`, `LIBRARY_ADMIN_PASSWORD` và `LIBRARY_SECRET_KEY`. Không dùng giá trị demo hoặc khóa mặc định trong môi trường triển khai.

## Chức năng

- Đăng nhập và đăng xuất thủ thư.
- Thêm, xem, sửa, tìm kiếm, sắp xếp và xóa mềm sách/độc giả; khôi phục từ thùng rác.
- Lập phiếu mượn, ghi nhận trả sách, theo dõi hạn trả và phí trễ hạn.
- Trang tổng quan hiển thị đầu sách, số bản có thể mượn, độc giả, lượt mượn đang mở và lượt quá hạn.
- Lưu dữ liệu dạng JSON UTF-8 trong `data/library.txt` và bản sao nhị phân `data/library.dat`.

Thời hạn mượn mặc định là 14 ngày. Phí trễ hạn là 5.000₫ cho mỗi ngày quá hạn.

## Dữ liệu TXT và DAT

`data/library.txt` là dữ liệu JSON dạng văn bản có các collection `books`, `readers` và `loans`. Ví dụ cấu trúc rút gọn:

```json
{
  "books": [
    {
      "id": "B001",
      "title": "Dế Mèn Phiêu Lưu Ký",
      "author": "Tô Hoài",
      "category": "Văn học",
      "year": 1941,
      "quantity": 3,
      "is_deleted": false
    }
  ],
  "readers": [],
  "loans": []
}
```

Ứng dụng tạo hoặc cập nhật hai tệp khi lưu dữ liệu. Nếu tệp TXT bị thiếu, dữ liệu có thể được phục hồi từ DAT; nếu DAT bị thiếu, ứng dụng tạo lại từ TXT. Lỗi dữ liệu TXT hiện có sẽ được báo rõ thay vì âm thầm bỏ qua.

**Lưu ý an toàn:** DAT sử dụng định dạng pickle của Python. Chỉ mở tệp được tạo bởi ứng dụng và đặt trong thư mục dữ liệu đáng tin cậy; không thay thế bằng pickle tải từ nguồn khác. Không tải tệp dữ liệu do người dùng cung cấp lên máy chủ này.

## Kịch bản demo

1. Đăng nhập bằng tài khoản demo.
2. Tìm kiếm sách trong **Kho sách**, thử sắp xếp theo tên hoặc năm xuất bản.
3. Thêm một đầu sách và một hồ sơ độc giả.
4. Tạo phiếu mượn, kiểm tra hạn trả 14 ngày và ghi nhận trả.
5. Xóa mềm đầu sách/độc giả, mở **Thùng rác** và khôi phục.
6. Khởi động lại ứng dụng để kiểm tra dữ liệu đã lưu trong `data/library.txt` và `data/library.dat`.

## Chạy kiểm thử

Từ thư mục `library-management`:

```powershell
python -m unittest discover -s tests -v
python -m compileall library app.py
```

## Tài liệu nhóm

- [Mẫu phân công nhóm (3 thành viên)](docs/team-assignment-template.md)
- [Mẫu tổng kết dự án](docs/project-summary-template.md)
