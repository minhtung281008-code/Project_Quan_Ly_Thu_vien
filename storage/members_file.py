from config import MEMBERS_PATH
from models import Member
from storage.text_io import read_records, write_records


def load_members(path: str = MEMBERS_PATH) -> tuple[list[Member], list[str]]:
    members: list[Member] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()

    for line_number, fields in read_records(path):
        if len(fields) != 4:
            warnings.append(f"Dòng {line_number}: bản ghi bạn đọc không đủ hoặc thừa trường.")
            continue

        member_id = fields[0].strip()
        name = fields[1].strip()
        contact = fields[2].strip()
        if not member_id or not name or not contact:
            warnings.append(f"Dòng {line_number}: bản ghi bạn đọc thiếu thông tin bắt buộc.")
            continue

        try:
            is_deleted = int(fields[3].strip())
        except ValueError:
            warnings.append(f"Dòng {line_number}: trạng thái xóa mềm của bạn đọc không hợp lệ.")
            continue

        if is_deleted not in (0, 1):
            warnings.append(f"Dòng {line_number}: trạng thái xóa mềm của bạn đọc phải là 0 hoặc 1.")
            continue

        if member_id in seen_ids:
            warnings.append(f"Dòng {line_number}: mã bạn đọc '{member_id}' bị trùng.")
            continue

        seen_ids.add(member_id)
        members.append(
            Member(
                member_id=member_id,
                name=name,
                contact=contact,
                is_deleted=is_deleted,
            )
        )

    return members, warnings


def save_members(members: list[Member], path: str = MEMBERS_PATH) -> None:
    rows: list[list[str]] = []
    seen_ids: set[str] = set()
    for member in members:
        member_id = member.member_id.strip()
        name = member.name.strip()
        contact = member.contact.strip()
        if not member_id or not name or not contact:
            raise ValueError("Thông tin bạn đọc không được để trống.")
        if member_id in seen_ids:
            raise ValueError(f"Mã bạn đọc '{member_id}' bị trùng.")
        if member.is_deleted not in (0, 1):
            raise ValueError("Trạng thái xóa mềm của bạn đọc phải là 0 hoặc 1.")

        seen_ids.add(member_id)
        rows.append([member_id, name, contact, str(member.is_deleted)])

    write_records(path, rows)
