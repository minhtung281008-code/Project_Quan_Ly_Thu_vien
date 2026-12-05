import tempfile
import unittest
from pathlib import Path

from auth import hash_password
from models import Account
from storage.accounts_file import load_accounts, save_accounts


class AccountsFileTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.accounts_path = Path(self.temp_dir.name) / "nested" / "accounts.txt"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_file_creates_and_persists_hashed_default_account(self):
        accounts, warnings = load_accounts(str(self.accounts_path))

        self.assertEqual(warnings, [])
        self.assertEqual([account.username for account in accounts], ["admin"])
        self.assertTrue(accounts[0].password_hash.startswith("pbkdf2_sha256$"))
        self.assertTrue(self.accounts_path.is_file())
        self.assertNotIn("admin123", self.accounts_path.read_text(encoding="utf-8"))

    def test_existing_account_hash_reloads_without_changing(self):
        first_load, _ = load_accounts(str(self.accounts_path))
        original_contents = self.accounts_path.read_text(encoding="utf-8")

        reloaded_accounts, warnings = load_accounts(str(self.accounts_path))

        self.assertEqual(warnings, [])
        self.assertEqual(reloaded_accounts, first_load)
        self.assertEqual(self.accounts_path.read_text(encoding="utf-8"), original_contents)

    def test_malformed_rows_and_hashes_return_line_numbered_warnings(self):
        valid_hash = hash_password("valid-password")
        malformed_salt_hash = "pbkdf2_sha256$600000$" + ("00" * 15) + "  $" + ("00" * 32)
        self.accounts_path.parent.mkdir(parents=True)
        self.accounts_path.write_text(
            f"missing separator\nbroken|sha256$1$00$00\nbad-salt|{malformed_salt_hash}\ngood|{valid_hash}\n",
            encoding="utf-8",
        )

        accounts, warnings = load_accounts(str(self.accounts_path))

        self.assertEqual([account.username for account in accounts], ["good"])
        self.assertEqual(len(warnings), 3)
        self.assertIn("Dòng 1", warnings[0])
        self.assertIn("Dòng 2", warnings[1])
        self.assertIn("Dòng 3", warnings[2])

    def test_existing_file_without_valid_accounts_is_never_replaced(self):
        self.accounts_path.parent.mkdir(parents=True)
        original_contents = b"invalid-row\n"
        self.accounts_path.write_bytes(original_contents)

        accounts, warnings = load_accounts(str(self.accounts_path))

        self.assertEqual(accounts, [])
        self.assertEqual(len(warnings), 1)
        self.assertEqual(self.accounts_path.read_bytes(), original_contents)

    def test_save_accounts_persists_hash_and_never_plaintext_password(self):
        password_hash = hash_password("secret")
        save_accounts([Account("reader", password_hash)], str(self.accounts_path))

        self.assertEqual(
            self.accounts_path.read_text(encoding="utf-8"),
            f"reader|{password_hash}\n",
        )
        self.assertNotIn("secret", self.accounts_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
