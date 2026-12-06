import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from models import AppState, Loan, Member
from services.members_service import (
    add_member,
    restore_member,
    search_members,
    soft_delete_member,
    update_member,
)
from storage.members_file import load_members, save_members


class MembersTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.members_path = str(Path(self.temp_dir.name) / "members.txt")
        self.state = AppState()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_load_members_round_trip_and_warnings(self):
        member = Member("M001", "Phạm Thị Hoa", "hoa@example.com", 0)
        save_members([member], self.members_path)

        content = Path(self.members_path).read_text(encoding="utf-8")
        content += "M002|Thiếu liên hệ\n"
        content += "M003|Lê Văn D|0901234567|9\n"
        Path(self.members_path).write_text(content, encoding="utf-8")

        loaded, warnings = load_members(self.members_path)
        self.assertEqual(loaded, [member])
        self.assertEqual(len(warnings), 2)
        self.assertIn("Dòng 2", warnings[0])
        self.assertIn("Dòng 3", warnings[1])

    def test_add_update_soft_delete_restore_and_search_member(self):
        member = add_member(
            self.state,
            "M001",
            "Nguyễn Minh Anh",
            "0912345678",
            members_path=self.members_path,
        )
        update_member(
            self.state,
            "M001",
            contact="minhanh@example.com",
            members_path=self.members_path,
        )
        self.assertEqual(member.contact, "minhanh@example.com")

        soft_delete_member(self.state, "M001", members_path=self.members_path)
        self.assertEqual(member.is_deleted, 1)
        self.assertEqual(search_members(self.state, "Minh"), [])

        # ID cannot be reused while soft-deleted
        with self.assertRaises(ValueError):
            add_member(
                self.state,
                "M001",
                "Người khác",
                "0999999999",
                members_path=self.members_path,
            )

        restore_member(self.state, "M001", members_path=self.members_path)
        self.assertEqual(member.is_deleted, 0)
        self.assertEqual(len(search_members(self.state, "minhanh")), 1)

    def test_cannot_soft_delete_member_with_active_loan(self):
        add_member(self.state, "M001", "Nguyễn A", "0900000001", self.members_path)
        today = date(2026, 12, 1)
        self.state.loans.append(
            Loan("L001", "B001", "M001", today, today + timedelta(days=14), None)
        )

        with self.assertRaises(ValueError):
            soft_delete_member(self.state, "M001", members_path=self.members_path)


if __name__ == "__main__":
    unittest.main()
