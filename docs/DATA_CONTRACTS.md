# Hợp đồng dữ liệu

## Đường dẫn

`config.py` định nghĩa đường dẫn tuyệt đối từ thư mục dự án:

| Hằng | Tệp |
|---|---|
| `BOOKS_PATH` | `data/books.txt` |
| `MEMBERS_PATH` | `data/members.txt` |
| `ACCOUNTS_PATH` | `data/accounts.txt` |
| `LOANS_PATH` | `data/loans.dat` |

## Bản ghi

| Tệp | Thứ tự trường |
|---|---|
| `books.txt` | `book_id|title|author|category|year|total|available|is_deleted` |
| `members.txt` | `member_id|name|contact|is_deleted` |
| `accounts.txt` | `username|password_hash` |
| `loans.dat` | Danh sách đối tượng `Loan` được lưu nhị phân bằng pickle cục bộ |

Các tệp văn bản là UTF-8; mỗi hàng dữ liệu chiếm một dòng, trường phân cách bằng `|`. Giá trị trường không được chứa `|`, CR hoặc LF. Bản ghi lỗi phải có cảnh báo nêu số dòng; lỗi encoding hoặc filesystem phải được hiển thị rõ, không trả về dữ liệu thành công giả.

## Model dự kiến

- `Book`: `book_id`, `title`, `author`, `category`, `year`, `total`, `available`, `is_deleted`.
- `Member`: `member_id`, `name`, `contact`, `is_deleted`.
- `Loan`: `loan_id`, `book_id`, `member_id`, `borrow_date`, `due_date`, `return_date` (có thể chưa trả).
- `Account`: `username`, `password_hash`.
- `AppState`: danh sách books, members, loans và accounts.

`is_deleted` là số nguyên `0` hoặc `1`. ID không được tái sử dụng, kể cả ID của bản ghi đã xóa mềm. `loans.dat` chỉ được đọc từ dữ liệu do ứng dụng cục bộ tạo; không tải hoặc mở pickle không đáng tin cậy.

## Tài khoản

Hash có dạng `pbkdf2_sha256$iterations$salt_hex$digest_hex`, dùng salt ngẫu nhiên và tối thiểu 600.000 vòng. Tệp chỉ chứa username và hash, không bao giờ chứa mật khẩu thuần. Nếu tệp đã tồn tại, không tự thay thế bằng tài khoản mặc định.

## Dữ liệu Flask cũ

`data/library.txt` và `data/library.dat` thuộc schema Flask trước đây. Chúng không phải đầu vào của các loader Console và phải được giữ nguyên trong quá trình chuyển đổi.
