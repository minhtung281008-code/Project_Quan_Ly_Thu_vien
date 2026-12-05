import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from auth import hash_password
from main import main, run_app
from models import Account
from storage.accounts_file import save_accounts


class ReconfigurableStream:
    def __init__(self):
        self.encoding = None

    def reconfigure(self, *, encoding):
        self.encoding = encoding


class MainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = hash_password("secret")

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.accounts_path = Path(self.temp_dir.name) / "accounts.txt"
        save_accounts([Account("admin", self.password_hash)], str(self.accounts_path))

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_with_input(self, input_text):
        output = StringIO()
        with patch("sys.stdin", StringIO(input_text)), redirect_stdout(output):
            run_app(str(self.accounts_path))
        return output.getvalue()

    def test_main_configures_console_streams_for_utf8(self):
        streams = [ReconfigurableStream() for _ in range(3)]
        with (
            patch("sys.stdin", streams[0]),
            patch("sys.stdout", streams[1]),
            patch("sys.stderr", streams[2]),
            patch("main.run_app") as run_app_mock,
        ):
            main()

        self.assertEqual([stream.encoding for stream in streams], ["utf-8"] * 3)
        run_app_mock.assert_called_once_with()

    def test_invalid_login_retries_then_successfully_enters_menu(self):
        output = self.run_with_input("admin\nwrong\nadmin\nsecret\n0\n0\n")

        self.assertIn("Tên đăng nhập hoặc mật khẩu không đúng.", output)
        self.assertEqual(output.count("=== MENU CHÍNH ==="), 1)
        self.assertNotIn("secret", output)

    def test_menu_routes_all_unfinished_features_back_to_main_menu(self):
        output = self.run_with_input("admin\nsecret\n1\n2\n3\n4\n0\n0\n")

        self.assertIn("Quản lý sách chưa triển khai.", output)
        self.assertIn("Quản lý bạn đọc chưa triển khai.", output)
        self.assertIn("Mượn và trả sách chưa triển khai.", output)
        self.assertIn("Quá hạn và thống kê chưa triển khai.", output)
        self.assertEqual(output.count("=== MENU CHÍNH ==="), 5)

    def test_zero_at_main_menu_logs_out_and_returns_to_login(self):
        output = self.run_with_input("admin\nsecret\n0\nadmin\nsecret\n0\n0\n")

        self.assertEqual(output.count("=== MENU CHÍNH ==="), 2)
        self.assertIn("Đã đăng xuất.", output)
        self.assertGreaterEqual(output.count("Tên đăng nhập (0 để thoát): "), 2)

    def test_zero_at_login_exits_without_authenticating(self):
        output = self.run_with_input("0\n")

        self.assertIn("Đã thoát chương trình.", output)
        self.assertNotIn("=== MENU CHÍNH ===", output)

    def test_file_without_valid_accounts_is_not_overwritten_or_looped(self):
        original_contents = b"invalid-row\n"
        self.accounts_path.write_bytes(original_contents)

        output = self.run_with_input("")

        self.assertIn("Không có tài khoản hợp lệ.", output)
        self.assertIn("Dòng 1", output)
        self.assertNotIn("Tên đăng nhập (0 để thoát): ", output)
        self.assertEqual(self.accounts_path.read_bytes(), original_contents)


if __name__ == "__main__":
    unittest.main()
