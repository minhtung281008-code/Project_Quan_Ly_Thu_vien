from config import MEMBERS_PATH
from models import AppState, Member
from services.validators import validate_text_field
from storage.members_file import save_members


def find_member(state: AppState, member_id: str, include_deleted: bool = False) -> Member | None:
    target = member_id.strip()
    for member in state.members:
        if member.member_id == target and (include_deleted or member.is_deleted == 0):
            return member
    return None


def add_member(
    state: AppState,
    member_id: str,
    name: str,
    contact: str,
    members_path: str = MEMBERS_PATH,
) -> Member:
    cleaned_id = validate_text_field(member_id, "Mã bạn đọc")
    cleaned_name = validate_text_field(name, "Họ tên")
    cleaned_contact = validate_text_field(contact, "Thông tin liên hệ")

    if find_member(state, cleaned_id, include_deleted=True) is not None:
        raise ValueError(f"Mã bạn đọc '{cleaned_id}' đã tồn tại (bao gồm cả bạn đọc đã xóa mềm).")

    member = Member(
        member_id=cleaned_id,
        name=cleaned_name,
        contact=cleaned_contact,
        is_deleted=0,
    )
    state.members.append(member)
    try:
        save_members(state.members, members_path)
    except Exception:
        state.members.pop()
        raise
    return member


def update_member(
    state: AppState,
    member_id: str,
    name: str | None = None,
    contact: str | None = None,
    members_path: str = MEMBERS_PATH,
) -> Member:
    member = find_member(state, member_id, include_deleted=False)
    if member is None:
        raise ValueError(f"Không tìm thấy bạn đọc đang hoạt động với mã '{member_id.strip()}'.")

    old_name, old_contact = member.name, member.contact
    new_name = validate_text_field(name, "Họ tên") if name is not None else member.name
    new_contact = (
        validate_text_field(contact, "Thông tin liên hệ")
        if contact is not None
        else member.contact
    )

    member.name = new_name
    member.contact = new_contact
    try:
        save_members(state.members, members_path)
    except Exception:
        member.name, member.contact = old_name, old_contact
        raise
    return member


def soft_delete_member(
    state: AppState,
    member_id: str,
    members_path: str = MEMBERS_PATH,
) -> Member:
    member = find_member(state, member_id, include_deleted=False)
    if member is None:
        raise ValueError(f"Không tìm thấy bạn đọc đang hoạt động với mã '{member_id.strip()}'.")

    has_active_loan = any(
        loan.member_id == member.member_id and loan.return_date is None
        for loan in state.loans
    )
    if has_active_loan:
        raise ValueError("Không thể xóa bạn đọc đang có phiếu mượn chưa trả.")

    member.is_deleted = 1
    try:
        save_members(state.members, members_path)
    except Exception:
        member.is_deleted = 0
        raise
    return member


def restore_member(
    state: AppState,
    member_id: str,
    members_path: str = MEMBERS_PATH,
) -> Member:
    member = find_member(state, member_id, include_deleted=True)
    if member is None:
        raise ValueError(f"Không tìm thấy bạn đọc với mã '{member_id.strip()}'.")
    if member.is_deleted == 0:
        raise ValueError("Bạn đọc này đang hoạt động, không cần khôi phục.")

    member.is_deleted = 0
    try:
        save_members(state.members, members_path)
    except Exception:
        member.is_deleted = 1
        raise
    return member


def search_members(
    state: AppState,
    keyword: str,
    include_deleted: bool = False,
) -> list[Member]:
    term = keyword.strip().casefold()
    results = []
    for member in state.members:
        if not include_deleted and member.is_deleted != 0:
            continue
        if not term or (
            term in member.member_id.casefold()
            or term in member.name.casefold()
            or term in member.contact.casefold()
        ):
            results.append(member)
    return results
