# Bảng Phân Công Công Việc — Nhóm 3 Thành Viên (Tùng, Minh, Khiêm)

Cả 3 thành viên đều phụ trách **Backend (Python FastAPI + SQLite)** và phối hợp nối với **Frontend (Next.js)**. Mỗi thành viên sở hữu trực tiếp các file riêng để tự code, tự viết test và giải thích được toàn bộ phần mình khi demo.

| Thành viên | Vai trò | Module BE sở hữu | Nhiệm vụ chính theo tuần |
|---|---|---|---|
| **Tùng** | Backend — Core & Sách | `backend/app/db.py`, `backend/app/config.py`, `backend/app/schemas/book.py`, `backend/app/services/book_service.py`, `backend/app/routers/books.py`, `backend/init_db.py` | - Khởi tạo SQLite schema & script `init_db.py`<br>- CRUD Sách (thêm, xem, sửa, chống trùng mã)<br>- Tìm kiếm, sắp xếp, xóa mềm & thùng rác/khôi phục Sách<br>- Docker Compose & `README.md` |
| **Minh** | Backend — Mượn/Trả & Báo cáo | `backend/app/schemas/loan.py`, `backend/app/services/loan_service.py`, `backend/app/services/report_service.py`, `backend/app/routers/loans.py`, `backend/app/routers/stats.py` | - Duyệt yêu cầu đặt mượn & tạo phiếu mượn trực tiếp<br>- Gia hạn phiếu mượn (+7 ngày) & trả sách tính phạt (`5.000đ/ngày`)<br>- API Thống kê biểu đồ Dashboard<br>- Xuất báo cáo CSV & snapshot `.txt`/`.dat` |
| **Khiêm** | Backend — Auth & Bạn đọc | `backend/app/schemas/auth.py`, `backend/app/schemas/member.py`, `backend/app/services/auth_service.py`, `backend/app/services/member_service.py`, `backend/app/routers/auth.py`, `backend/app/routers/members.py` | - Đăng ký, đăng nhập (`PBKDF2-SHA256`), cookie/JWT session<br>- Phân quyền RBAC (`librarian` vs `reader`)<br>- CRUD Bạn đọc, xóa mềm/khôi phục, lịch sử mượn theo bạn đọc<br>- API đặt mượn & xem phiếu cá nhân ở Cổng Bạn đọc |

## Quy trình phối hợp
1. **Chốt hợp đồng trước khi code**: Mọi endpoint mới phải khớp [docs/API_SPEC.md](API_SPEC.md).
2. **Mỗi thành viên viết test cho module mình**: `backend/tests/test_books.py` (Tùng), `test_loans.py` (Minh), `test_auth_members.py` (Khiêm).
3. **Review chéo hàng tuần**: Mỗi bạn đọc code của 2 bạn còn lại để nắm luồng tổng thể khi demo.
