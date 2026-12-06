# Hợp Đồng API (REST Spec) — Backend FastAPI & Frontend Next.js

Base URL mặc định: `http://127.0.0.1:8000` (Swagger UI: `/docs`).

## 1. Hệ thống & Auth (`Khiêm`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/health` | Public | Kiểm tra trạng thái Backend & SQLite |
| `POST` | `/api/auth/register` | Public | Đăng ký tài khoản Bạn đọc (`role = reader`) |
| `POST` | `/api/auth/login` | Public | Đăng nhập, set cookie session `HttpOnly` |
| `POST` | `/api/auth/logout` | Logged in | Đăng xuất, xóa cookie |
| `GET` | `/api/auth/me` | Logged in | Lấy thông tin tài khoản hiện tại + `role` |

## 2. Sách & Thùng rác (`Tùng`)
| Method | Endpoint | Quyền | Mô tả |
|---|---|---|---|
| `GET` | `/api/books` | Public / Logged in | Tìm kiếm (`q`), lọc (`category`, `only_available`), sắp xếp (`sort_by`, `order`), `deleted=false/true` |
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
| `GET` | `/api/stats` | `librarian` | KPI tổng quan + dữ liệu biểu đồ theo ngày/thể loại |
| `GET` | `/api/reports/export.csv` | `librarian` | Tải file báo cáo CSV |
| `POST` | `/api/reports/snapshot` | `librarian` | Xuất đồng bộ `data/books.txt` & `data/loans.dat` |
