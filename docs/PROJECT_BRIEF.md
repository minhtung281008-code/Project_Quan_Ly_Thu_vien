# Project brief — Libra

## Mục tiêu

Xây dựng một ứng dụng Console tiếng Việt để quản lý các dữ liệu và nghiệp vụ thư viện cơ bản bằng Python. Dự án được chia thành task nhỏ, có thể kiểm thử và bàn giao cho nhóm ba người.

## Phạm vi

Roadmap gồm nền tảng tài khoản, mô hình dữ liệu, lưu trữ tệp, quản lý sách và bạn đọc, mượn-trả, theo dõi quá hạn/phí, tìm kiếm, báo cáo, kiểm thử tích hợp và demo. Danh sách đầy đủ nằm ở [TASKS.md](TASKS.md).

Trong giai đoạn nền tảng, Task 1–4 chuẩn bị cấu hình, tài liệu, model/UI, lưu trữ văn bản, tài khoản và vòng lặp Console. Các menu nghiệp vụ hiện còn là kế hoạch; chỉ ghi nhận hoàn thành sau khi code và kiểm thử có thật.

## Công nghệ và giới hạn

- Python 3.10+; chỉ dùng thư viện chuẩn.
- Console tương tác, đơn người dùng, lưu cục bộ.
- Không có Flask, frontend web, database hoặc dịch vụ mạng trong sản phẩm đích.
- Repository GitHub: [Project_Quan_Ly_Thu_vien](https://github.com/minhtung281008-code/Project_Quan_Ly_Thu_vien), nhánh chính `main`.
- Mã Flask cũ có thể khôi phục từ Git commit `5d0c6af`.

## Tiêu chí nghiệm thu dự kiến

- Tên và dữ liệu được kiểm tra, trim phù hợp và lỗi được trình bày bằng tiếng Việt.
- Dữ liệu văn bản UTF-8 có schema ổn định; lỗi đọc/ghi không bị báo thành công giả.
- Mật khẩu chỉ lưu hash PBKDF2 có salt; tài khoản demo chỉ dùng cho môi trường học tập cục bộ.
- Mỗi nghiệp vụ có test tự động; CI chạy unittest và compileall trên Python 3.10, 3.13.
- README và tài liệu phản ánh đúng chức năng đã triển khai, không nhận vơ roadmap là tính năng hiện có.
