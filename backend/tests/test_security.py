"""Security regression tests covering TP-01 through TP-16."""

from __future__ import annotations

import csv
import io
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config  # noqa: E402
from app.db import _CompatRow, _translate_sql_to_postgres, get_connection  # noqa: E402
from app.deps import create_session_token, verify_session_token  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import auth as auth_router  # noqa: E402
from app.services import mail_service, member_service, otp_service  # noqa: E402
from init_db import init_database  # noqa: E402


class TestSecurityHardening(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "sec_test.db"
        self.export_dir = Path(self._tmp.name) / "exports"
        self._saved_env = {
            k: os.environ.get(k)
            for k in (
                "DATABASE_PATH",
                "EXPORT_DIR",
                "APP_ENV",
                "ADMIN_BOOTSTRAP_USERNAME",
                "ADMIN_BOOTSTRAP_PASSWORD",
                "OTP_REQUIRED",
            )
        }
        os.environ["DATABASE_PATH"] = str(self.db_path)
        os.environ["EXPORT_DIR"] = str(self.export_dir)
        os.environ.pop("APP_ENV", None)
        os.environ.pop("ADMIN_BOOTSTRAP_USERNAME", None)
        os.environ.pop("ADMIN_BOOTSTRAP_PASSWORD", None)
        os.environ.pop("OTP_REQUIRED", None)
        init_database(self.db_path)
        self.transport = httpx.ASGITransport(app=app)

    def tearDown(self) -> None:
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def _client(self, cookies: dict[str, str] | None = None) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=cookies,
        )

    def test_production_refuses_demo_seed_and_requires_strong_bootstrap(self) -> None:
        prod_db = Path(self._tmp.name) / "prod.db"
        os.environ["APP_ENV"] = "production"
        os.environ.pop("ADMIN_BOOTSTRAP_USERNAME", None)
        os.environ.pop("ADMIN_BOOTSTRAP_PASSWORD", None)

        with self.assertRaises(RuntimeError):
            init_database(prod_db)

        prod_db2 = Path(self._tmp.name) / "prod2.db"
        os.environ["ADMIN_BOOTSTRAP_USERNAME"] = "root_librarian"
        os.environ["ADMIN_BOOTSTRAP_PASSWORD"] = "short"
        with self.assertRaises(RuntimeError):
            init_database(prod_db2)

        prod_db3 = Path(self._tmp.name) / "prod3.db"
        os.environ["ADMIN_BOOTSTRAP_PASSWORD"] = "S3cureBootstrap!Pass#2026"
        init_database(prod_db3)

        with get_connection(prod_db3) as conn:
            users = [r["username"] for r in conn.execute("SELECT username FROM accounts").fetchall()]
            mem_count = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        self.assertEqual(users, ["root_librarian"])
        self.assertEqual(mem_count, 0)

    def test_production_jwt_secret_and_subkey_separation(self) -> None:
        self.assertTrue(config.is_production("Production"))
        self.assertTrue(config.is_production("prod"))
        self.assertFalse(config.is_production("development"))

        with self.assertRaises(RuntimeError):
            config.validate_jwt_secret(config._DEV_JWT_SECRET, production=True)
        with self.assertRaises(RuntimeError):
            config.validate_jwt_secret("too-short-secret", production=True)
        config.validate_jwt_secret("a" * 32, production=True)

        self.assertNotEqual(config.SESSION_SIGNING_SECRET, config.OTP_SIGNING_SECRET)

        with self.assertRaises(ValueError):
            create_session_token(
                {"id": 1, "username": "admin", "full_name": "Admin", "role": "librarian"},
                secret="",
            )
        self.assertIsNone(verify_session_token("abc.def", secret=""))

    async def test_otp_lockout_preserves_cooldown_and_login_uniformity(self) -> None:
        sent: list[tuple[str, str, str]] = []

        def fake_send(to_email: str, code: str, purpose: str, ttl_minutes: int) -> str:
            sent.append((to_email, code, purpose))
            return "console"

        with mock.patch("app.services.mail_service.send_otp_email", side_effect=fake_send):
            async with self._client() as client:
                reg_body = {
                    "username": "lock_user",
                    "password": "StrongPassword123",
                    "full_name": "Lock Test",
                    "email": "lock.test@gmail.com",
                }
                first = await client.post("/api/auth/register/request-otp", json=reg_body)
                self.assertEqual(first.status_code, 200)
                real_code = sent[0][1]
                wrong = "000000" if real_code != "000000" else "111111"

                for _ in range(otp_service.OTP_MAX_ATTEMPTS):
                    bad = await client.post(
                        "/api/auth/register/verify-otp",
                        json={"email": reg_body["email"], "otp": wrong},
                    )
                    self.assertEqual(bad.status_code, 400)

                # Even after lockout deleted the OTP row, cooldown MUST still block resend with 429
                retry = await client.post("/api/auth/register/request-otp", json=reg_body)
                self.assertEqual(retry.status_code, 429)

                # Unknown login email cooldown MUST also return 429 (prevents enumeration oracle)
                g1 = await client.post("/api/auth/login/request-otp", json={"email": "nobody@gmail.com"})
                self.assertEqual(g1.status_code, 200)
                g2 = await client.post("/api/auth/login/request-otp", json={"email": "nobody@gmail.com"})
                self.assertEqual(g2.status_code, 429)

                # Verify-otp error for nonexistent email matches error for wrong OTP
                v_ghost = await client.post(
                    "/api/auth/login/verify-otp",
                    json={"email": "nobody@gmail.com", "otp": "123456"},
                )
                self.assertEqual(v_ghost.status_code, 400)

                with get_connection(self.db_path) as conn:
                    conn.execute(
                        "UPDATE accounts SET email = ? WHERE username = 'docgia1'",
                        ("docgia1@gmail.com",),
                    )
                    conn.commit()
                r_real = await client.post("/api/auth/login/request-otp", json={"email": "docgia1@gmail.com"})
                self.assertEqual(r_real.status_code, 200)
                real_login_otp = sent[-1][1]
                wrong_login = "000000" if real_login_otp != "000000" else "111111"
                v_wrong = await client.post(
                    "/api/auth/login/verify-otp",
                    json={"email": "docgia1@gmail.com", "otp": wrong_login},
                )
                self.assertEqual(v_wrong.status_code, 400)
                self.assertEqual(v_ghost.json()["detail"], v_wrong.json()["detail"])

    async def test_login_rate_limiting(self) -> None:
        async with self._client() as client:
            for _ in range(10):
                res = await client.post(
                    "/api/auth/login",
                    json={"username": "admin", "password": "wrong-password"},
                )
                self.assertEqual(res.status_code, 401)
            blocked = await client.post(
                "/api/auth/login",
                json={"username": "admin", "password": "wrong-password"},
            )
            self.assertEqual(blocked.status_code, 429)
            self.assertIn("retry-after", {k.lower() for k in blocked.headers.keys()})

    async def test_session_revocation_on_logout_and_deleted_account_me_401(self) -> None:
        async with self._client() as client:
            login_res = await client.post(
                "/api/auth/login",
                json={"username": "docgia1", "password": "123456"},
            )
            self.assertEqual(login_res.status_code, 200)
            captured_cookie = login_res.cookies.get(config.SESSION_COOKIE_NAME)
            self.assertIsNotNone(captured_cookie)

            # Logout increments token_version server-side
            logout_res = await client.post("/api/auth/logout")
            self.assertEqual(logout_res.status_code, 200)

        # Replaying old valid-signature cookie MUST be rejected with 401
        async with self._client(cookies={config.SESSION_COOKIE_NAME: str(captured_cookie)}) as replay:
            me_res = await replay.get("/api/auth/me")
            self.assertEqual(me_res.status_code, 401)

        # Deleted account in DB MUST make /api/auth/me return 401 (no fail-open cookie fallback)
        ghost_token = create_session_token(
            {"id": 9999, "username": "ghost", "full_name": "Ghost", "role": "reader", "member_id": None}
        )
        async with self._client(cookies={config.SESSION_COOKIE_NAME: ghost_token}) as ghost_client:
            self.assertEqual((await ghost_client.get("/api/auth/me")).status_code, 401)

        # Soft-deleting reader blocks login and active loan renewal
        with get_connection(self.db_path) as conn:
            conn.execute("UPDATE members SET is_deleted = 1 WHERE member_id = 'DG001'")
            conn.execute(
                "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES ('L901', 'PFP191', 'DG001', ?, ?, NULL, 0, 0, 'active')",
                (date.today().isoformat(), (date.today() + timedelta(days=7)).isoformat()),
            )
            conn.commit()

        async with self._client() as client:
            blocked_login = await client.post(
                "/api/auth/login",
                json={"username": "docgia1", "password": "123456"},
            )
            self.assertEqual(blocked_login.status_code, 401)

        stale_reader_token = create_session_token(
            {"id": 4, "username": "docgia1", "full_name": "Nguyễn Hoàng Nam", "role": "reader", "member_id": "DG001"}
        )
        async with self._client(cookies={config.SESSION_COOKIE_NAME: stale_reader_token}) as r_client:
            self.assertEqual((await r_client.post("/api/loans/L901/renew")).status_code, 401)

    async def test_csv_formula_injection_neutralized(self) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                ("DG900", "=CMD|' /C calc'!A0", "evil@example.com"),
            )
            conn.execute(
                "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES ('L990', 'PFP191', 'DG900', ?, ?, NULL, 0, 0, 'pending')",
                (date.today().isoformat(), (date.today() + timedelta(days=14)).isoformat()),
            )
            conn.commit()

        admin_cookie = {
            config.SESSION_COOKIE_NAME: create_session_token(
                {"id": 1, "username": "admin", "full_name": "Thủ thư Tùng", "role": "librarian", "member_id": None}
            )
        }
        async with self._client(cookies=admin_cookie) as client:
            res = await client.get("/api/reports/export.csv")
            self.assertEqual(res.status_code, 200)
            rows = list(csv.DictReader(io.StringIO(res.content.decode("utf-8-sig"))))
            evil_row = next(r for r in rows if r["loan_id"] == "L990")
            self.assertEqual(evil_row["member_name"], "'=CMD|' /C calc'!A0")

    async def test_csrf_cross_site_rejected_and_security_headers_present(self) -> None:
        admin_cookie = {
            config.SESSION_COOKIE_NAME: create_session_token(
                {"id": 1, "username": "admin", "full_name": "Thủ thư Tùng", "role": "librarian", "member_id": None}
            )
        }
        async with self._client(cookies=admin_cookie) as client:
            # Untrusted Origin rejected
            bad_origin = await client.post(
                "/api/reports/snapshot",
                headers={"Origin": "https://evil.example"},
            )
            self.assertEqual(bad_origin.status_code, 403)

            # Cross-site Sec-Fetch-Site rejected
            bad_fetch = await client.post(
                "/api/reports/snapshot",
                headers={"Sec-Fetch-Site": "cross-site"},
            )
            self.assertEqual(bad_fetch.status_code, 403)

            # Security headers present & health omits env
            health = await client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertNotIn("env", health.json())
            self.assertEqual(health.headers.get("x-content-type-options"), "nosniff")
            self.assertEqual(health.headers.get("x-frame-options"), "DENY")

            me = await client.get("/api/auth/me")
            self.assertEqual(me.status_code, 200)
            self.assertEqual(me.headers.get("cache-control"), "no-store")

    async def test_trash_books_require_librarian(self) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute("UPDATE books SET is_deleted = 1 WHERE book_id = 'OPT301'")
            conn.commit()

        async with self._client() as anon:
            self.assertEqual((await anon.get("/api/books", params={"deleted": "true"})).status_code, 403)
            self.assertEqual((await anon.get("/api/books/OPT301")).status_code, 404)

        reader_cookie = {
            config.SESSION_COOKIE_NAME: create_session_token(
                {"id": 4, "username": "docgia1", "full_name": "Nguyễn Hoàng Nam", "role": "reader", "member_id": "DG001"}
            )
        }
        async with self._client(cookies=reader_cookie) as reader:
            self.assertEqual((await reader.get("/api/books", params={"deleted": "true"})).status_code, 403)
            self.assertEqual((await reader.get("/api/books/OPT301")).status_code, 404)

        admin_cookie = {
            config.SESSION_COOKIE_NAME: create_session_token(
                {"id": 1, "username": "admin", "full_name": "Thủ thư Tùng", "role": "librarian", "member_id": None}
            )
        }
        async with self._client(cookies=admin_cookie) as admin:
            trash_list = await admin.get("/api/books", params={"deleted": "true"})
            self.assertEqual(trash_list.status_code, 200)
            self.assertIn("OPT301", [b["book_id"] for b in trash_list.json()])
            self.assertEqual((await admin.get("/api/books/OPT301")).status_code, 200)

    def test_fresh_seed_inventory_invariant(self) -> None:
        with get_connection(self.db_path) as conn:
            rows = conn.execute("SELECT book_id, total, available FROM books").fetchall()
            loans_count = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        self.assertEqual(len(rows), 43)
        self.assertEqual(loans_count, 0)
        mismatches = [
            (r["book_id"], r["total"], r["available"])
            for r in rows
            if int(r["total"]) != int(r["available"])
        ]
        self.assertEqual(mismatches, [])

    def test_member_service_vn_lower_and_case_insensitive_id(self) -> None:
        hits = member_service.list_members(q="NGUYỄN HOÀNG NAM", db_path=self.db_path)
        self.assertEqual([m.member_id for m in hits], ["DG001"])

        member = member_service.get_member("dg001", db_path=self.db_path)
        self.assertEqual(member.member_id, "DG001")

        loans = member_service.get_member_loans("dg001", db_path=self.db_path)
        self.assertEqual(loans, [])

    def test_mail_subject_strips_crlf_headers(self) -> None:
        captured: dict[str, object] = {}

        class FakeSMTP:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self, context=None):
                pass

            def login(self, user, password):
                pass

            def send_message(self, msg):
                captured["subject"] = msg["Subject"]

        with mock.patch.dict(
            os.environ,
            {
                "SMTP_USER": "sender@example.com",
                "SMTP_PASSWORD": "app-password-test",
                "SMTP_HOST": "smtp.example.com",
                "SMTP_PORT": "587",
            },
            clear=False,
        ), mock.patch("app.services.mail_service.smtplib.SMTP", FakeSMTP):
            channel = mail_service.send_overdue_reminder_email(
                to_email="reader@example.com",
                member_name="Test Reader",
                loan_id="L001",
                book_title="Bad Title\r\nBcc: attacker@evil.example",
                due_date="2026-01-01",
                overdue_days=3,
                estimated_fine=15000,
            )
        self.assertEqual(channel, "smtp")
        subject = str(captured["subject"])
        self.assertNotIn("\r", subject)
        self.assertNotIn("\n", subject)

    def test_client_ip_respects_trusted_proxy_count(self) -> None:
        class FakeClient:
            host = "10.0.0.1"

        class FakeRequest:
            def __init__(self, xff: str):
                self.client = FakeClient()
                self.headers = {"x-forwarded-for": xff} if xff else {}

        with mock.patch.object(auth_router, "TRUSTED_PROXY_COUNT", 0):
            self.assertEqual(auth_router._client_ip(FakeRequest("1.2.3.4, 5.6.7.8")), "10.0.0.1")

        with mock.patch.object(auth_router, "TRUSTED_PROXY_COUNT", 1):
            self.assertEqual(auth_router._client_ip(FakeRequest("9.9.9.9, 203.0.113.5")), "203.0.113.5")
            self.assertEqual(auth_router._client_ip(FakeRequest("")), "10.0.0.1")

        with mock.patch.object(auth_router, "TRUSTED_PROXY_COUNT", 2):
            self.assertEqual(auth_router._client_ip(FakeRequest("1.1.1.1, 198.51.100.7, 203.0.113.5")), "198.51.100.7")
            self.assertEqual(auth_router._client_ip(FakeRequest("198.51.100.7")), "10.0.0.1")

    def test_postgres_sql_translator_and_compat_row(self) -> None:
        # PRAGMA statements become no-ops
        self.assertEqual(_translate_sql_to_postgres("PRAGMA foreign_keys = ON;"), (None, False, False))

        # BEGIN IMMEDIATE translates to BEGIN flag
        self.assertEqual(_translate_sql_to_postgres("BEGIN IMMEDIATE"), ("BEGIN", True, False))

        # vn_lower, MIN(total, available + 1), ? -> %s, literal % -> %%, string literals preserved
        sql, is_begin, ret_id = _translate_sql_to_postgres(
            "UPDATE books SET available = MIN(total, available + 1) "
            "WHERE vn_lower(book_id) = vn_lower(?) AND title LIKE '%?%'"
        )
        self.assertFalse(is_begin)
        self.assertFalse(ret_id)
        self.assertEqual(
            sql,
            "UPDATE books SET available = LEAST(total, available + 1) "
            "WHERE LOWER(book_id) = LOWER(%s) AND title LIKE '%%?%%'",
        )

        # INSERT INTO accounts / email_otps append RETURNING id
        ins_sql, _, wants_ret = _translate_sql_to_postgres(
            "INSERT INTO accounts (username, password_hash) VALUES (?, ?)"
        )
        self.assertTrue(wants_ret)
        self.assertEqual(
            ins_sql,
            "INSERT INTO accounts (username, password_hash) VALUES (%s, %s) RETURNING id",
        )

        # executemany disables RETURNING id
        ins_many, _, wants_ret_many = _translate_sql_to_postgres(
            "INSERT INTO email_otps (email, code_hash) VALUES (?, ?)",
            allow_returning_id=False,
        )
        self.assertFalse(wants_ret_many)
        self.assertNotIn("RETURNING", ins_many or "")

        # _CompatRow supports both name and integer index lookup
        row = _CompatRow({"id": 7, "username": "admin"})
        self.assertEqual(row["username"], "admin")
        self.assertEqual(row[0], 7)
        self.assertEqual(row[1], "admin")
        self.assertEqual(list(row.keys()), ["id", "username"])


if __name__ == "__main__":
    unittest.main()
