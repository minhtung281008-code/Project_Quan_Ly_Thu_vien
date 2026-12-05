# Roadmap và phân vai đề xuất

Các nhãn A/B/C là vai trò tạm để lập kế hoạch cho nhóm ba người, không phải tên hoặc phân công đã được xác nhận. Điền tên thật sau khi nhóm thống nhất trong [mẫu phân công](team-assignment-template.md). Trạng thái dưới đây mô tả roadmap; không đồng nghĩa chức năng đã hoàn tất.

| # | Công việc | Vai trò đề xuất |
|---:|---|---|
| 1 | Tạo repository `main`, cấu hình, tài liệu onboarding và CI | C |
| 2 | Xây dựng dataclass model và helper nhập/xuất Console | A |
| 3 | Xây dựng đọc/ghi văn bản UTF-8 an toàn và sao lưu lỗi | B |
| 4 | Xây dựng tài khoản, xác thực và vòng lặp menu chính | C |
| 5 | Cài quy tắc thêm, sửa, xem và kiểm tra sách | A |
| 6 | Hoàn thiện menu sách, tìm kiếm và sắp xếp | A |
| 7 | Cài quy tắc hồ sơ bạn đọc và kiểm tra ID | B |
| 8 | Hoàn thiện menu bạn đọc, xóa mềm và khôi phục | B |
| 9 | Cài quy tắc tạo phiếu mượn và kiểm tra điều kiện | A + B |
| 10 | Cài quy tắc trả sách, hạn trả và phí quá hạn | B |
| 11 | Tích hợp lưu/đọc các bản ghi nghiệp vụ và khôi phục lỗi | B + C |
| 12 | Hoàn thiện lịch sử, tìm kiếm và kiểm tra trạng thái bản ghi | A |
| 13 | Xây dựng menu báo cáo và thống kê | C |
| 14 | Chạy kiểm thử tích hợp, sửa lỗi và xác nhận luồng biên | A + B + C |
| 15 | Chuẩn bị demo, tổng kết, review tài liệu và bàn giao | A + B + C |

## Quy ước hoàn thành

- Chia mỗi công việc thành thay đổi nhỏ; viết test trước cho hành vi mới.
- Không đánh dấu task hoàn tất nếu chưa chạy lệnh kiểm thử phù hợp.
- Làm trên nhánh `feature/<ten-ngan>` hoặc `fix/<ten-ngan>` khi nhóm bắt đầu cộng tác; review qua pull request trước khi nhập vào `main`.
- Ghi quyết định và kết quả kiểm thử vào pull request. Không push hoặc tạo remote nếu chưa được nhóm cho phép.
- Task 1–4 là phạm vi nền tảng đã duyệt; các task nghiệp vụ tiếp theo vẫn là roadmap.
