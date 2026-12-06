# Luồng Nghiệp Vụ, Quy Tắc & Màn Hình: Quản Lý Thư Viện (`docs/ba/02-flows.md`)

> Tài liệu này mô tả chương trình làm gì từng bước. Tên hàm và định dạng file xem `03-spec.md`. Sơ đồ xem `docs/diagrams/architecture.md`.

## 1. Luồng Nghiệp Vụ Chính (Happy Path Flows)

### Flow 1: Đăng nhập & Đăng xuất (Thủ thư)
1. Chương trình nạp dữ liệu và in cảnh báo nếu có (file thiếu, dòng hỏng).
2. Màn hình đăng nhập: nhập username và password. Nhập `0` ở ô username để thoát chương trình.
3. Đúng → vào menu chính. Sai → báo "Sai tên đăng nhập hoặc mật khẩu" và hỏi lại.
4. Chọn `0` ở menu chính → đăng xuất, quay về màn hình đăng nhập.

### Flow 2: Thêm & Sửa Sách (Bạn đọc làm tương tự)
1. Menu 1 → Thêm sách. Mã tự sinh (`B001`, `B002`...). Nhập tên, tác giả, thể loại, năm xuất bản, tổng số bản.
2. Dữ liệu sai (rỗng, có ký tự `|`, tổng số bản nhỏ hơn 1, năm ngoài 1000–2100) → báo lỗi và nhập lại. Hợp lệ → thêm với `available` bằng `total`, rồi lưu file.
3. Sửa: nhập mã sách → nhập giá trị mới cho trường cần đổi. Đổi `total` thì `available` đổi theo cùng mức chênh; `total` không được nhỏ hơn số bản đang cho mượn.

### Flow 3: Xóa mềm & Khôi phục (Sách, Bạn đọc)
1. Chọn xóa → nhập mã → xác nhận (y/n).
2. Nếu bản ghi còn phiếu mượn chưa trả → từ chối và báo lý do. Ngược lại đổi `is_deleted` thành 1 và lưu file. **Không xóa dòng khỏi file.**
3. Bản ghi biến khỏi danh sách thường, tìm kiếm và sắp xếp.
4. Mục "Xem danh sách đã xóa" liệt kê các bản ghi có `is_deleted` = 1; chọn mã để khôi phục (`is_deleted` về 0).

### Flow 4: Tìm kiếm & Sắp xếp
1. Tìm: nhập từ khóa → hiện các bản ghi đang hoạt động có chứa từ khóa (không phân biệt hoa thường). Không có → "Không tìm thấy".
2. Sắp xếp: chọn tiêu chí (sách: tên, năm, số bản còn; bạn đọc: tên, mã) và chiều tăng/giảm → hiện danh sách đã sắp xếp. Danh sách gốc không bị đổi thứ tự.

### Flow 5: Mượn Sách
1. Menu 3 → Mượn sách → nhập mã bạn đọc và mã sách.
2. Kiểm tra theo thứ tự: bạn đọc tồn tại và chưa xóa mềm → sách tồn tại và chưa xóa mềm → sách còn ít nhất 1 bản → bạn đọc đang có dưới 3 phiếu chưa trả.
3. Thành công: tạo phiếu `L001`..., `due_date` bằng hôm nay cộng 14 ngày, `available` giảm 1, lưu `loans.dat` và `books.txt`. In phiếu và hạn trả.

### Flow 6: Trả Sách & Tiền Phạt
1. Menu 3 → Trả sách → nhập mã phiếu (hoặc chọn trong danh sách phiếu đang mượn của một bạn đọc).
2. Phiếu phải tồn tại và chưa trả. Ghi `return_date` là hôm nay, `available` tăng 1.
3. Trả trễ → in số ngày trễ và tiền phạt (số ngày nhân 1.000đ). Đúng hạn → tiền phạt 0.
4. Lưu file.

### Flow 7: Quá Hạn & Thống kê
1. Menu 4 → liệt kê phiếu chưa trả có `due_date` nhỏ hơn hôm nay, kèm số ngày trễ và tiền phạt tạm tính.
2. Hiện tổng tiền phạt và 3 sách được mượn nhiều nhất.

---

## 2. Quy Tắc Nghiệp Vụ & Vòng Đời (Business Rules & State Machine)

### Vòng đời bản ghi Sách / Bạn đọc (`is_deleted`)
```text
HOẠT ĐỘNG (0) --xóa mềm--> ĐÃ XÓA MỀM (1)
ĐÃ XÓA MỀM (1) --khôi phục--> HOẠT ĐỘNG (0)
```

### Vòng đời Phiếu mượn
```text
ĐANG MƯỢN (return_date trống) --trả sách--> ĐÃ TRẢ (có return_date)
```
"Quá hạn" không phải trạng thái được lưu: tính ra khi `return_date` trống và `due_date` nhỏ hơn hôm nay.

### Bảng Quy Tắc Cốt Lõi

| # | Quy tắc | Giá trị / Xử lý |
|---|---|---|
| R1 | Hạn mượn | 14 ngày (`LOAN_DAYS`) |
| R2 | Số phiếu chưa trả tối đa mỗi bạn đọc | 3 (`MAX_ACTIVE_LOANS`) |
| R3 | Tiền phạt | 1.000đ nhân số ngày trễ, mỗi cuốn, không âm (`FINE_PER_DAY`) |
| R4 | Mã bản ghi | `B001`, `M001`, `L001`; không dùng lại, kể cả mã đã xóa mềm |
| R5 | Xóa mềm | Chỉ đổi `is_deleted`, không xóa bản ghi khỏi file |
| R6 | Xóa mềm sách hoặc bạn đọc còn phiếu chưa trả | Từ chối, báo lỗi |
| R7 | Mượn sách đã xóa mềm hoặc cho bạn đọc đã xóa mềm | Từ chối, báo lỗi |
| R8 | Phiếu mượn là lịch sử | Không xóa |
| R9 | Ký tự dấu gạch đứng `\|` trong dữ liệu văn bản | Không cho nhập, báo lỗi |
| R10 | Lưu file | Sau mỗi thay đổi |

---

## 3. Các Trường Hợp Biên & Trạng Thái Lỗi (Edge Cases & Error States)

| Tình huống | Chương trình xử lý |
|---|---|
| Nhập rỗng | Báo lỗi và hỏi lại |
| Nhập chữ ở ô cần số | Hỏi lại, không văng lỗi |
| Mã trùng (kể cả mã đã xóa mềm) | Từ chối thêm |
| Không tìm thấy mã | Báo "Không tìm thấy ..." |
| Mượn sách đã hết bản | Từ chối: "Sách đã hết bản" |
| Bạn đọc đã có 3 phiếu chưa trả | Từ chối |
| Trả phiếu đã trả hoặc không tồn tại | Từ chối |
| Xóa mềm sách/bạn đọc còn phiếu chưa trả | Từ chối |
| Sửa `total` nhỏ hơn số bản đang cho mượn | Từ chối |
| File dữ liệu chưa có | Tạo file rỗng và báo |
| Dòng `.txt` sai số trường hoặc sai kiểu số | Bỏ qua dòng, báo "tên file dòng N" |
| File `.dat` hỏng | Sao lưu thành `.bak`, báo, bắt đầu với danh sách rỗng, không để chương trình văng |
| Đăng nhập sai | Báo lỗi, cho thử lại |

---

## 4. Thực Thể Dữ Liệu Cốt Lõi (Core Data Entities)

### Book (Sách) — `books.txt`
| Trường | Kiểu | Ghi chú |
|---|---|---|
| `book_id` | str | `B001`..., duy nhất, không dùng lại |
| `title` | str | Không rỗng |
| `author` | str | Không rỗng |
| `category` | str | Thể loại |
| `year` | int | 1000–2100 |
| `total` | int | Tổng số bản, từ 1 |
| `available` | int | Số bản còn trong kho, từ 0 đến `total` |
| `is_deleted` | int | 0 hoặc 1 |

### Member (Bạn đọc) — `members.txt`
| Trường | Kiểu | Ghi chú |
|---|---|---|
| `member_id` | str | `M001`..., duy nhất, không dùng lại |
| `name` | str | Không rỗng |
| `contact` | str | Lớp hoặc số điện thoại |
| `is_deleted` | int | 0 hoặc 1 |

### Loan (Phiếu mượn) — `loans.dat`
| Trường | Kiểu | Ghi chú |
|---|---|---|
| `loan_id` | str | `L001`... |
| `book_id` | str | Sách được mượn |
| `member_id` | str | Bạn đọc mượn |
| `borrow_date` | date | Ngày mượn |
| `due_date` | date | Hạn trả |
| `return_date` | date hoặc None | Trống nếu chưa trả |

### Account (Tài khoản) — `accounts.txt`
| Trường | Kiểu | Ghi chú |
|---|---|---|
| `username` | str | Duy nhất |
| `password_hash` | str | SHA-256 dạng hex |

---

## 5. Danh Sách Màn Hình & Wireframe Cốt Lõi

### Danh sách màn hình / menu
1. Đăng nhập
2. Menu chính: 1 Quản lý sách, 2 Quản lý bạn đọc, 3 Mượn/trả sách, 4 Quá hạn và tiền phạt, 0 Đăng xuất
3. Menu sách: 1 Thêm, 2 Xem danh sách, 3 Sửa, 4 Xóa mềm, 5 Tìm kiếm, 6 Sắp xếp, 7 Danh sách đã xóa và khôi phục, 0 Quay lại
4. Menu bạn đọc: giống menu sách
5. Menu mượn/trả: 1 Mượn sách, 2 Trả sách, 3 Lịch sử mượn của một bạn đọc, 0 Quay lại
6. Màn hình quá hạn và thống kê

### Wireframe A. Đăng nhập
```text
==============================
   QUẢN LÝ THƯ VIỆN - ĐĂNG NHẬP
==============================
Tên đăng nhập (0 để thoát): admin
Mật khẩu: ********
> Đăng nhập thành công.
```

### Wireframe B. Danh sách sách (sau khi sắp xếp)
```text
Mã    Tên sách              Tác giả       Năm   Còn/Tổng
B002  Dế Mèn Phiêu Lưu Ký   Tô Hoài       1941   2/3
B001  Lão Hạc               Nam Cao       1943   1/1
(2 sách đang hoạt động)
```

### Wireframe C. Mượn sách
```text
Mã bạn đọc: M001
Mã sách: B002
> Đã tạo phiếu L003. Hạn trả: 20/12/2026. Còn lại 1 bản.
```
