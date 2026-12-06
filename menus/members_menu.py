from config import MEMBERS_PATH
from models import AppState, Member
from services.members_service import (
    add_member,
    find_member,
    restore_member,
    search_members,
    soft_delete_member,
    update_member,
)
from ui import ask_text, confirm, print_table


def _print_members(members: list[Member]) -> None:
    headers = ["Mã bạn đọc", "Họ tên", "Liên hệ", "Trạng thái"]
    rows = [
        [
            member.member_id,
            member.name,
            member.contact,
            "Đã xóa" if member.is_deleted else "Hoạt động",
        ]
        for member in members
    ]
    print_table(headers, rows)


def run_members_menu(state: AppState, members_path: str = MEMBERS_PATH) -> None:
    while True:
        print()
        print("=== QUẢN LÝ BẠN ĐỌC ===")
        print("1. Xem danh sách bạn đọc")
        print("2. Thêm bạn đọc mới")
        print("3. Cập nhật thông tin bạn đọc")
        print("4. Tìm kiếm bạn đọc")
        print("5. Xóa mềm bạn đọc")
        print("6. Khôi phục bạn đọc đã xóa")
        print("0. Quay lại menu chính")
        choice = ask_text("Chọn chức năng: ")

        if choice == "0":
            return
        if choice == "1":
            include_deleted = confirm("Hiển thị cả bạn đọc đã xóa mềm? (c/k): ")
            members = [m for m in state.members if include_deleted or m.is_deleted == 0]
            _print_members(members)
        elif choice == "2":
            member_id = ask_text("Mã bạn đọc: ")
            name = ask_text("Họ tên: ")
            contact = ask_text("Thông tin liên hệ: ")
            try:
                member = add_member(state, member_id, name, contact, members_path)
                print(f"Đã thêm bạn đọc '{member.name}' ({member.member_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "3":
            member_id = ask_text("Nhập mã bạn đọc cần sửa: ")
            existing = find_member(state, member_id, include_deleted=False)
            if existing is None:
                print("Không tìm thấy bạn đọc đang hoạt động với mã này.")
                continue
            print("Nhấn Enter để giữ nguyên giá trị hiện tại.")
            name = ask_text(f"Họ tên [{existing.name}]: ", allow_empty=True)
            contact = ask_text(f"Liên hệ [{existing.contact}]: ", allow_empty=True)
            try:
                updated = update_member(
                    state,
                    member_id,
                    name=name or None,
                    contact=contact or None,
                    members_path=members_path,
                )
                print(f"Đã cập nhật bạn đọc '{updated.name}' ({updated.member_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "4":
            keyword = ask_text("Từ khóa tìm kiếm (Enter để xem tất cả): ", allow_empty=True)
            _print_members(search_members(state, keyword))
        elif choice == "5":
            member_id = ask_text("Nhập mã bạn đọc cần xóa mềm: ")
            if not confirm(f"Bạn có chắc muốn xóa mềm bạn đọc '{member_id}'? (c/k): "):
                print("Đã hủy thao tác.")
                continue
            try:
                member = soft_delete_member(state, member_id, members_path)
                print(f"Đã xóa mềm bạn đọc '{member.name}' ({member.member_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        elif choice == "6":
            member_id = ask_text("Nhập mã bạn đọc cần khôi phục: ")
            try:
                member = restore_member(state, member_id, members_path)
                print(f"Đã khôi phục bạn đọc '{member.name}' ({member.member_id}).")
            except (ValueError, OSError) as error:
                print(f"Lỗi: {error}")
        else:
            print("Lựa chọn không hợp lệ.")
