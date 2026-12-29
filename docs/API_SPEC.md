# Hợp Đồng API (REST Spec) — Backend FastAPI & Frontend Next.js

Base URL mặc định: `http://127.0.0.1:8000` (Swagger UI: `/docs`).

## 1. Hệ thống & Auth (`Khiêm`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/health` | Public | Kiểm tra trạng thái Backend & SQLite |
| `POST` | `/api/auth/register/request-otp` | Public | Kiểm tra dữ liệu đăng ký, gửi mã OTP 6 số tới Gmail (hết hạn 10 phút, chờ 60s mới gửi lại, tối đa 5 lần nhập sai) |
| `POST` | `/api/auth/register/verify-otp` | Public | Nhập `{email, otp}` đúng thì tạo tài khoản `reader` + hồ sơ bạn đọc, set cookie session |
| `POST` | `/api/auth/register` | Public | Đăng ký trực tiếp không OTP — bị chặn (`403`) trừ khi `OTP_REQUIRED=false` |
| `POST` | `/api/auth/login` | Public | Đăng nhập bằng **tên đăng nhập hoặc Gmail** + mật khẩu, set cookie `HttpOnly` |
| `POST` | `/api/auth/login/request-otp` | Public | Gửi OTP tới Gmail của tài khoản (phản hồi chung, không lộ email có tồn tại hay không) |
| `POST` | `/api/auth/login/verify-otp` | Public | Đăng nhập không mật khẩu bằng `{email, otp}` |
| `POST` | `/api/auth/logout` | Logged in | Đăng xuất, xóa cookie |
| `GET` | `/api/auth/me` | Logged in | Lấy thông tin tài khoản hiện tại + `role` |

## 2. Sách & Thùng rác (`Tùng`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/books` | Public / Logged in | Tìm kiếm (`q`), lọc (`category`, `only_available`), sắp xếp (`sort_by`, `order`), `deleted=false/true` |
| `GET` | `/api/books/{book_id}` | Public / Logged in | Lấy chi tiết 1 đầu sách theo `book_id` |
| `POST` | `/api/books` | `librarian` | Thêm sách mới (chặn trùng `book_id`) |
| `PUT` | `/api/books/{book_id}` | `librarian` | Cập nhật thông tin sách |
| `DELETE` | `/api/books/{book_id}` | `librarian` | Xóa mềm (chặn nếu đang có phiếu `active`) |
| `POST` | `/api/books/{book_id}/restore` | `librarian` | Khôi phục sách từ thùng rác |

## 3. Bạn đọc (`Khiêm`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/members` | `librarian` | Danh sách bạn đọc (`q`, `deleted=false/true`) |
| `POST` | `/api/members` | `librarian` | Thêm bạn đọc mới |
| `PUT` | `/api/members/{member_id}` | `librarian` | Cập nhật thông tin bạn đọc |
| `DELETE` | `/api/members/{member_id}` | `librarian` | Xóa mềm bạn đọc (chặn nếu còn phiếu chưa trả) |
| `POST` | `/api/members/{member_id}/restore` | `librarian` | Khôi phục bạn đọc |
| `GET` | `/api/members/{member_id}/loans` | `librarian` | Lịch sử mượn trả của 1 bạn đọc |

## 4. Mượn / Trả / Gia hạn & Báo cáo (`Minh`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/loans` | `librarian` | Danh sách phiếu (`status=all/pending/active/overdue/returned`) |
| `GET` | `/api/loans/my` | `reader` | Phiếu mượn cá nhân của bạn đọc đang đăng nhập |
| `POST` | `/api/loans/request` | `reader` | Bạn đọc gửi yêu cầu đặt mượn (`status = pending`) |
| `POST` | `/api/loans` | `librarian` | Thủ thư tạo phiếu mượn trực tiếp (`status = active`) |
| `POST` | `/api/loans/{loan_id}/approve` | `librarian` | Duyệt yêu cầu đặt mượn (`pending` -> `active`) |
| `POST` | `/api/loans/{loan_id}/reject` | `librarian` | Từ chối yêu cầu đặt mượn (`pending` -> `rejected`) |
| `POST` | `/api/loans/{loan_id}/renew` | `librarian` / `reader` | Gia hạn thêm 7 ngày (tối đa 1 lần, khi chưa quá hạn) |
| `POST` | `/api/loans/{loan_id}/return` | `librarian` | Trả sách & tự động tính phạt (`5.000đ/ngày` quá hạn) |
| `POST` | `/api/loans/{loan_id}/remind` | `librarian` | Gửi email nhắc trả sách cho 1 phiếu đang mượn quá hạn |
| `POST` | `/api/loans/remind-overdue` | `librarian` | Gửi email nhắc trả sách hàng loạt cho tất cả phiếu quá hạn |
| `GET` | `/api/stats` | `librarian` | KPI tổng quan + dữ liệu biểu đồ theo ngày/thể loại |
| `GET` | `/api/reports/export.csv` | `librarian` | Tải file báo cáo CSV |
| `POST` | `/api/reports/snapshot` | `librarian` | Xuất đồng bộ `data/books.txt` & `data/loans.dat` |
