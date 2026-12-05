import unittest

from auth import check_login, hash_password
from models import Account


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = hash_password("secret-password")
        cls.accounts = [Account("admin", cls.password_hash)]

    def test_check_login_accepts_correct_password_and_rejects_wrong_or_unknown_user(self):
        self.assertTrue(check_login(self.accounts, "admin", "secret-password"))
        self.assertFalse(check_login(self.accounts, "admin", "wrong-password"))
        self.assertFalse(check_login(self.accounts, "unknown", "secret-password"))

    def test_check_login_rejects_empty_password_and_malformed_hash(self):
        self.assertFalse(check_login(self.accounts, "admin", ""))
        malformed_hashes = (
            "sha256$600000$00$00",
            "pbkdf2_sha256$bad$00$00",
            "pbkdf2_sha256$600000$not-hex$00",
            "pbkdf2_sha256$600000$00$00",
            "pbkdf2_sha256$600000$" + ("00" * 16) + "$" + ("00" * 32) + "$extra",
        )
        for password_hash in malformed_hashes:
            with self.subTest(password_hash=password_hash):
                account = Account("admin", password_hash)
                self.assertFalse(check_login([account], "admin", "secret-password"))

    def test_hash_password_uses_random_salt_and_does_not_store_plaintext(self):
        first_hash = hash_password("secret-password")
        second_hash = hash_password("secret-password")

        self.assertNotEqual(first_hash, second_hash)
        self.assertNotIn("secret-password", first_hash)
        algorithm, iterations, salt, digest = first_hash.split("$")
        self.assertEqual(algorithm, "pbkdf2_sha256")
        self.assertGreaterEqual(int(iterations), 600_000)
        self.assertEqual(len(bytes.fromhex(salt)), 16)
        self.assertEqual(len(bytes.fromhex(digest)), 32)


if __name__ == "__main__":
    unittest.main()
