# Đặc Tả Kỹ Thuật Chi Tiết — Quản Lý Thư Viện bằng Python (`docs/ba/03-spec.md`)

> **Quy ước chung**
> - Python 3.10+, chỉ thư viện chuẩn. Ngày dùng `datetime.date`.
> - Hàm trong `services/` không gọi `input()` hay `print()`. Lỗi dữ liệu báo bằng `ValueError` kèm thông báo tiếng Việt.
> - Hàm trong `storage/` trả về `(dữ liệu, danh sách cảnh báo)` khi đọc; không để chương trình văng traceback vì file thiếu hoặc hỏng.
> - Chữ ký hàm dưới đây là hợp đồng giữa ba thành viên. Muốn đổi phải báo cả nhóm.

## Phần A — Mô Hình Dữ Liệu & Định Dạng File

### A1. Dataclass (`models.py`)

```python
@dataclass
class Book:
    book_id: str
    title: str
    author: str
    category: str
    year: int
    total: int
    available: int
    is_deleted: int = 0

@dataclass
class Member:
    member_id: str
    name: str
    contact: str
    is_deleted: int = 0

@dataclass
class Loan:
    loan_id: str
    book_id: str
    member_id: str
    borrow_date: date
    due_date: date
    return_date: date | None = None

@dataclass
class Account:
    username: str
    password_hash: str

@dataclass
class AppState:
    books: list[Book] = field(default_factory=list)
    members: list[Member] = field(default_factory=list)
    loans: list[Loan] = field(default_factory=list)
    accounts: list[Account] = field(default_factory=list)
```

### A2. Hằng số (`config.py`)

```python
LOAN_DAYS = 14
MAX_ACTIVE_LOANS = 3
FINE_PER_DAY = 1000
BOOKS_PATH = 'data/books.txt'
MEMBERS_PATH = 'data/members.txt'
ACCOUNTS_PATH = 'data/accounts.txt'
LOANS_PATH = 'data/loans.dat'
```

### A3. File dữ liệu

| File | Loại | Nội dung | Module |
|---|---|---|---|
| `data/accounts.txt` | Văn bản | Mỗi dòng một tài khoản | `storage/accounts_file.py` |
| `data/books.txt` | Văn bản | Mỗi dòng một sách | `storage/books_file.py` |
| `data/members.txt` | Văn bản | Mỗi dòng một bạn đọc | `storage/members_file.py` |
| `data/loans.dat` | Nhị phân | `list[Loan]` ghi bằng `pickle` | `storage/loans_file.py` |

Các trường trong file văn bản ngăn bằng dấu gạch đứng `|`, mã hóa UTF-8:

```text
# accounts.txt: username|password_hash
admin|240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9

# books.txt: book_id|title|author|category|year|total|available|is_deleted
B001|Dế Mèn Phiêu Lưu Ký|Tô Hoài|Thiếu nhi|1941|3|2|0

# members.txt: member_id|name|contact|is_deleted
M001|Nguyễn Văn An|CE180001|0
```

Quy tắc đọc/ghi:
- Đọc: bỏ dòng trống; dòng sai số trường hoặc không đổi được số thì bỏ qua và thêm cảnh báo "tên file dòng N: ...".
- File chưa có: tạo file rỗng (riêng `accounts.txt` tạo kèm tài khoản `admin` / `admin123`) và thêm thông báo.
- Ghi: ghi ra file tạm rồi `os.replace` sang file thật để mất điện giữa chừng không làm hỏng file.
- File hỏng không đọc được (`.dat`): sao lưu thành `<tên file>.bak`, trả về danh sách rỗng kèm cảnh báo nêu đường dẫn `.bak`.

### A4. Khác biệt file văn bản và file nhị phân (để giải thích khi demo)

| | File văn bản (`.txt`) | File nhị phân (`.dat`, pickle) |
|---|---|---|
| Đọc bằng mắt | Mở bằng Notepad đọc được | Không đọc được |
| Cách ghi | Tự biến từng trường thành chữ và ghép dòng | Ghi nguyên đối tượng Python |
| Ngày tháng, `None` | Phải tự đổi qua lại thành chữ | Giữ nguyên kiểu |
| Dùng cho | Dữ liệu danh mục cần kiểm tra bằng mắt (tài khoản, sách, bạn đọc) | Phiếu mượn có ngày tháng |

---

## Phần B — User Stories, Hợp Đồng Hàm & Tiêu Chí Nghiệm Thu

### US-01: Đăng nhập & Đăng xuất | `P0` | Thủ thư
**Module:** `auth.py`, `storage/accounts_file.py`, `main.py`

```python
def hash_password(password: str) -> str                      # SHA-256, dạng hex
def check_login(accounts: list[Account], username: str, password: str) -> bool
def load_accounts(path: str = ACCOUNTS_PATH) -> tuple[list[Account], list[str]]
def save_accounts(accounts: list[Account], path: str = ACCOUNTS_PATH) -> None
def main() -> None
```

**Tiêu chí nghiệm thu**
- Chưa có `accounts.txt` → được tạo với tài khoản `admin` / `admin123`.
- Sai mật khẩu hoặc sai tên đăng nhập → báo lỗi, cho nhập lại; không vào được menu quản lý.
- Đúng → vào menu chính; `0` ở menu chính → về màn hình đăng nhập; `0` ở màn hình đăng nhập → thoát chương trình.

### US-02: Quản lý Sách — CRUD, Xóa mềm, Khôi phục | `P0` | Thủ thư
**Module:** `services/books.py`, `menus/books_menu.py`

```python
def next_book_id(books: list[Book]) -> str                   # tính cả mã đã xóa mềm
def add_book(books: list[Book], book: Book) -> None
def list_books(books: list[Book]) -> list[Book]              # chỉ bản ghi đang hoạt động
def list_deleted_books(books: list[Book]) -> list[Book]
def find_book(books: list[Book], book_id: str, include_deleted: bool = False) -> Book
def update_book(books: list[Book], book_id: str, **changes) -> Book   # title, author, category, year, total
def soft_delete_book(books: list[Book], loans: list[Loan], book_id: str) -> None
def restore_book(books: list[Book], book_id: str) -> None
def run_books_menu(state: AppState) -> None
```

**Tiêu chí nghiệm thu**
- `add_book` báo `ValueError` khi: mã trùng (kể cả mã đã xóa mềm), tên hoặc tác giả rỗng, `total` nhỏ hơn 1, năm ngoài 1000–2100, hoặc chuỗi chứa `|`. Thêm thành công thì `available` bằng `total`.
- `next_book_id` không dùng lại mã đã xóa mềm (có `B003` đã xóa thì mã mới là `B004`).
- `soft_delete_book` chỉ đổi `is_deleted` thành 1; sách biến khỏi `list_books`, xuất hiện trong `list_deleted_books`; `restore_book` đưa về hoạt động.
- `soft_delete_book` báo lỗi nếu sách còn phiếu mượn chưa trả.
- `update_book`: đổi `total` thì `available` đổi theo cùng mức chênh; `total` không được nhỏ hơn số bản đang cho mượn.
- `find_book` không thấy mã → `ValueError('Không tìm thấy sách ...')`.

### US-03: Quản lý Bạn đọc — CRUD, Xóa mềm, Khôi phục | `P0` | Thủ thư
**Module:** `services/members.py`, `menus/members_menu.py`

```python
def next_member_id(members: list[Member]) -> str
def add_member(members: list[Member], member: Member) -> None
def list_members(members: list[Member]) -> list[Member]
def list_deleted_members(members: list[Member]) -> list[Member]
def find_member(members: list[Member], member_id: str, include_deleted: bool = False) -> Member
def update_member(members: list[Member], member_id: str, **changes) -> Member   # name, contact
def soft_delete_member(members: list[Member], loans: list[Loan], member_id: str) -> None
def restore_member(members: list[Member], member_id: str) -> None
def run_members_menu(state: AppState) -> None
```

**Tiêu chí nghiệm thu:** tương tự US-02 (mã trùng kể cả đã xóa, tên rỗng, chuỗi chứa `|`, không tìm thấy, không xóa mềm khi còn phiếu chưa trả, mã không dùng lại).

### US-04: Tìm kiếm & Sắp xếp | `P0` | Thủ thư
**Module:** `services/books.py`, `services/members.py`

```python
def search_books(books: list[Book], keyword: str) -> list[Book]
def sort_books(books: list[Book], key: str, descending: bool = False) -> list[Book]       # 'title', 'year', 'available'
def search_members(members: list[Member], keyword: str) -> list[Member]
def sort_members(members: list[Member], key: str, descending: bool = False) -> list[Member]   # 'name', 'member_id'
```

**Tiêu chí nghiệm thu**
- Tìm theo một phần mã, tên hoặc tác giả (sách) / mã hoặc tên (bạn đọc), không phân biệt hoa thường; chỉ tìm trong bản ghi đang hoạt động; không có kết quả trả `[]` và menu báo "Không tìm thấy".
- Sắp xếp tăng dần và giảm dần; ẩn bản ghi đã xóa mềm; không làm đổi thứ tự list gốc; `key` lạ → `ValueError`.

### US-05: Lưu & Đọc File | `P0` | Hệ thống
**Module:** `storage/text_io.py`, `books_file.py`, `members_file.py`, `loans_file.py`

```python
def read_records(path: str) -> list[tuple[int, list[str]]]       # (số dòng, các trường)
def write_records(path: str, rows: list[list[str]]) -> None
def backup_corrupt(path: str) -> str                             # trả về đường dẫn .bak
def load_books(path: str = BOOKS_PATH) -> tuple[list[Book], list[str]]
def save_books(books: list[Book], path: str = BOOKS_PATH) -> None
def load_members(path: str = MEMBERS_PATH) -> tuple[list[Member], list[str]]
def save_members(members: list[Member], path: str = MEMBERS_PATH) -> None
def load_loans(path: str = LOANS_PATH) -> tuple[list[Loan], list[str]]
def save_loans(loans: list[Loan], path: str = LOANS_PATH) -> None
```

**Tiêu chí nghiệm thu**
- Lưu rồi đọc lại giữ nguyên mọi trường, gồm `is_deleted`, `available`, ngày tháng và `return_date` trống.
- Quy tắc file thiếu, dòng hỏng, file hỏng như mục A3.
- Đóng chương trình rồi mở lại: dữ liệu và trạng thái xóa mềm không đổi.

### US-06: Mượn Sách | `P0` | Thủ thư
**Module:** `services/loans.py`, `menus/loans_menu.py`

```python
def next_loan_id(loans: list[Loan]) -> str
def active_loans(loans: list[Loan], member_id: str | None = None) -> list[Loan]   # return_date là None
def loan_history(loans: list[Loan], member_id: str) -> list[Loan]
def borrow_book(books: list[Book], members: list[Member], loans: list[Loan],
                book_id: str, member_id: str, today: date) -> Loan
def run_loans_menu(state: AppState) -> None
```

**Tiêu chí nghiệm thu**
- Mượn thành công: `due_date` bằng `today` cộng `LOAN_DAYS` ngày, `available` của sách giảm 1.
- Báo `ValueError` khi: sách hoặc bạn đọc không tồn tại hoặc đã xóa mềm; sách hết bản; bạn đọc đang có `MAX_ACTIVE_LOANS` phiếu chưa trả.

### US-07: Trả Sách & Tiền Phạt | `P0` | Thủ thư
**Module:** `services/loans.py`

```python
def calc_fine(loan: Loan, today: date) -> int
def return_book(books: list[Book], loans: list[Loan], loan_id: str, today: date) -> int   # trả về tiền phạt
```

**Tiêu chí nghiệm thu**
- `calc_fine` lấy ngày trả (hoặc `today` nếu chưa trả) trừ `due_date`, nhân `FINE_PER_DAY`, không âm. Đúng hạn là 0.
- `return_book` ghi `return_date`, tăng `available` 1, trả về tiền phạt (hạn 28/12, trả 31/12 → 3000).
- Trả phiếu đã trả hoặc phiếu không tồn tại → `ValueError`.

### US-08: Quá Hạn & Thống Kê | `P0` | Thủ thư
**Module:** `services/loans.py`, `menus/loans_menu.py`

```python
def overdue_loans(loans: list[Loan], today: date) -> list[Loan]       # chưa trả và due_date nhỏ hơn today
def total_fines(loans: list[Loan], today: date) -> int
def top_borrowed_books(loans: list[Loan], books: list[Book], n: int = 3) -> list[tuple[Book, int]]
```

**Tiêu chí nghiệm thu:** chỉ liệt kê phiếu chưa trả và quá hạn; tổng tiền phạt cộng cả phiếu đã trả trễ và phiếu đang quá hạn; top sách sắp theo số lần mượn giảm dần, tối đa `n`.

### US-09: Giao diện web mỏng | `P2` | Tùy chọn
Chỉ làm nếu qua cổng cuối tuần 3 (xem `04-tasks.md`). Dùng Flask gọi lại đúng `services/` và `storage/`: trang đăng nhập, danh sách và tìm kiếm sách, mượn/trả. Không viết lại nghiệp vụ; nhóm lập kế hoạch riêng trước khi bắt đầu.

---

## Phần C — Ma Trận Kiểm Tra Scope vs. User Stories

| Hạng mục MVP (xem `01-brief.md`, mục 3) | User Story |
|---|---|
| Đăng nhập / đăng xuất | US-01 |
| CRUD sách và bạn đọc | US-02, US-03 |
| Xóa mềm và khôi phục | US-02, US-03 |
| Tìm kiếm | US-04 |
| Sắp xếp | US-04 |
| Đọc/ghi `.txt` và `.dat` | US-05 (và US-01 cho `accounts.txt`) |
| Chức năng đặc trưng 1: mượn/trả | US-06, US-07 |
| Chức năng đặc trưng 2: quá hạn, tiền phạt | US-07, US-08 |
| Giao diện web (tùy chọn) | US-09 |
