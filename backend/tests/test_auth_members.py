"""API and service tests for Auth RBAC, Members CRUD, and Reader Portal Loans (Issue #55)."""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import httpx
from fastapi import FastAPI

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import FINE_PER_DAY, MAX_ACTIVE_LOANS, SESSION_COOKIE_NAME  # noqa: E402
from app.routers import auth, members, reader_loans  # noqa: E402
from init_db import init_database  # noqa: E402


def _build_test_app() -> FastAPI:
    test_app = FastAPI(title="LibraFlow Auth & Members Test App")
    test_app.include_router(auth.router)
    test_app.include_router(members.router)
    test_app.include_router(reader_loans.router)
    return test_app


class TestAuthMembersAndReaderLoans(unittest.IsolatedAsyncioTestCase):
    """End-to-end ASGI tests for auth, members, and reader loans on an isolated SQLite DB."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "test_auth_members.db"
        self._prev_db_env = os.environ.get("DATABASE_PATH")
        self._prev_otp_env = os.environ.get("OTP_REQUIRED")
        os.environ["DATABASE_PATH"] = str(self.db_path)
        os.environ["OTP_REQUIRED"] = "false"  # legacy direct-register flow under test
        init_database(self.db_path)

        self.test_app = _build_test_app()
        self.transport = httpx.ASGITransport(app=self.test_app)

    def tearDown(self) -> None:
        if self._prev_db_env is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self._prev_db_env
        if self._prev_otp_env is None:
            os.environ.pop("OTP_REQUIRED", None)
        else:
            os.environ["OTP_REQUIRED"] = self._prev_otp_env
        self._tmp_dir.cleanup()

    async def _login(self, client: httpx.AsyncClient, username: str, password: str) -> httpx.Response:
        return await client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )

    async def test_auth_register_login_me_logout_flow(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as client:
            # Unauthenticated /me returns 401
            res_unauth = await client.get("/api/auth/me")
            self.assertEqual(res_unauth.status_code, 401)

            # Register new reader account -> creates accounts + members
            res_reg = await client.post(
                "/api/auth/register",
                json={
                    "username": "docgia_moi",
                    "password": "secret123",
                    "full_name": "Trần Gia Huy",
                    "contact": "huy.tg@example.com",
                },
            )
            self.assertEqual(res_reg.status_code, 201)
            reg_user = res_reg.json()
            self.assertEqual(reg_user["username"], "docgia_moi")
            self.assertEqual(reg_user["role"], "reader")
            self.assertEqual(reg_user["member_id"], "DG003")
            self.assertIn(SESSION_COOKIE_NAME, res_reg.cookies)

            # Verify linked member row exists in SQLite
            conn = sqlite3.connect(self.db_path)
            try:
                member_row = conn.execute(
                    "SELECT member_id, name, contact, is_deleted FROM members WHERE member_id = ?",
                    ("DG003",),
                ).fetchone()
            finally:
                conn.close()
            self.assertIsNotNone(member_row)
            self.assertEqual(member_row[1], "Trần Gia Huy")
            self.assertEqual(member_row[2], "huy.tg@example.com")
            self.assertEqual(member_row[3], 0)

            # Duplicate username rejected with 400
            res_dup = await client.post(
                "/api/auth/register",
                json={
                    "username": "DOCGIA_MOI",
                    "password": "secret123",
                    "full_name": "Trùng Tên",
                    "contact": "dup@example.com",
                },
            )
            self.assertEqual(res_dup.status_code, 400)

            # /me works with session cookie
            res_me = await client.get("/api/auth/me")
            self.assertEqual(res_me.status_code, 200)
            self.assertEqual(res_me.json()["username"], "docgia_moi")

            # Logout clears cookie
            res_logout = await client.post("/api/auth/logout")
            self.assertEqual(res_logout.status_code, 200)
            self.assertIn("message", res_logout.json())

            # /me returns 401 after logout
            res_after_logout = await client.get("/api/auth/me")
            self.assertEqual(res_after_logout.status_code, 401)

            # Wrong password fails with 401
            res_bad_pw = await self._login(client, "admin", "wrong-password")
            self.assertEqual(res_bad_pw.status_code, 401)

            # Seeded librarian login succeeds and sets HttpOnly cookie
            res_login = await self._login(client, "admin", "123456")
            self.assertEqual(res_login.status_code, 200)
            self.assertEqual(res_login.json()["role"], "librarian")
            set_cookie_header = res_login.headers.get("set-cookie", "")
            self.assertIn("httponly", set_cookie_header.lower())
            self.assertIn(SESSION_COOKIE_NAME, set_cookie_header)

    async def test_rbac_enforcement_401_and_403(self) -> None:
        # Anonymous blocked with 401 on members and reader loan endpoints
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as anon_client:
            self.assertEqual((await anon_client.get("/api/members")).status_code, 401)
            self.assertEqual((await anon_client.get("/api/loans/my")).status_code, 401)
            self.assertEqual(
                (await anon_client.post("/api/loans/request", json={"book_id": "PFP191"})).status_code,
                401,
            )

        # Reader blocked with 403 on librarian-only members endpoints
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as reader_client:
            res_login = await self._login(reader_client, "docgia1", "123456")
            self.assertEqual(res_login.status_code, 200)
            self.assertEqual((await reader_client.get("/api/members")).status_code, 403)
            self.assertEqual(
                (
                    await reader_client.post(
                        "/api/members",
                        json={"member_id": "DG900", "name": "Test", "contact": "t@e.com"},
                    )
                ).status_code,
                403,
            )

        # Librarian blocked with 403 on reader-only loan endpoints
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as lib_client:
            res_login = await self._login(lib_client, "khiem", "123456")
            self.assertEqual(res_login.status_code, 200)
            self.assertEqual((await lib_client.get("/api/loans/my")).status_code, 403)
            self.assertEqual(
                (await lib_client.post("/api/loans/request", json={"book_id": "PFP191"})).status_code,
                403,
            )

    async def test_members_crud_soft_delete_restore_and_loan_history(self) -> None:
        # Seed one overdue active loan for DG001 to verify active-loan delete block & loan history
        today = date.today()
        overdue_borrow = (today - timedelta(days=20)).isoformat()
        overdue_due = (today - timedelta(days=4)).isoformat()
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
                ("L001", "PFP191", "DG001", overdue_borrow, overdue_due),
            )
            conn.commit()
        finally:
            conn.close()

        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as client:
            self.assertEqual((await self._login(client, "admin", "123456")).status_code, 200)

            # List seeded members + search by q
            res_list = await client.get("/api/members")
            self.assertEqual(res_list.status_code, 200)
            members_list = res_list.json()
            self.assertEqual([m["member_id"] for m in members_list], ["DG001", "DG002"])
            self.assertEqual(members_list[0]["active_loans"], 1)

            res_search = await client.get("/api/members", params={"q": "Thảo Vy"})
            self.assertEqual(res_search.status_code, 200)
            self.assertEqual([m["member_id"] for m in res_search.json()], ["DG002"])

            # Create member + duplicate check
            res_create = await client.post(
                "/api/members",
                json={
                    "member_id": "DG010",
                    "name": "Phạm Minh Anh",
                    "contact": "anh.pm@example.com",
                },
            )
            self.assertEqual(res_create.status_code, 201)
            self.assertEqual(res_create.json()["member_id"], "DG010")
            self.assertFalse(res_create.json()["is_deleted"])

            res_dup = await client.post(
                "/api/members",
                json={
                    "member_id": "DG010",
                    "name": "Duplicate",
                    "contact": "dup@example.com",
                },
            )
            self.assertEqual(res_dup.status_code, 400)

            # Update member + 404 for unknown
            res_upd = await client.put(
                "/api/members/DG010",
                json={"name": "Phạm Minh Anh (Updated)", "contact": "new@example.com"},
            )
            self.assertEqual(res_upd.status_code, 200)
            self.assertEqual(res_upd.json()["name"], "Phạm Minh Anh (Updated)")
            self.assertEqual(res_upd.json()["contact"], "new@example.com")

            res_404 = await client.put("/api/members/DG999", json={"name": "Ghost"})
            self.assertEqual(res_404.status_code, 404)

            # Soft-delete blocked for DG001 due to active loan
            res_blocked = await client.delete("/api/members/DG001")
            self.assertEqual(res_blocked.status_code, 400)
            self.assertIn("phiếu mượn", res_blocked.json()["detail"].lower())

            # Soft-delete succeeds for DG010
            res_del = await client.delete("/api/members/DG010")
            self.assertEqual(res_del.status_code, 200)
            self.assertTrue(res_del.json()["member"]["is_deleted"])

            # DG010 hidden from active list, visible in deleted=true
            active_ids = [m["member_id"] for m in (await client.get("/api/members")).json()]
            trash_ids = [
                m["member_id"]
                for m in (await client.get("/api/members", params={"deleted": "true"})).json()
            ]
            self.assertNotIn("DG010", active_ids)
            self.assertIn("DG010", trash_ids)

            # Restore DG010
            res_restore = await client.post("/api/members/DG010/restore")
            self.assertEqual(res_restore.status_code, 200)
            self.assertFalse(res_restore.json()["is_deleted"])

            # Restoring already active member fails with 400
            self.assertEqual((await client.post("/api/members/DG010/restore")).status_code, 400)

            # Member loan history joined with book title & overdue calculation
            res_hist = await client.get("/api/members/DG001/loans")
            self.assertEqual(res_hist.status_code, 200)
            hist = res_hist.json()
            self.assertEqual(len(hist), 1)
            self.assertEqual(hist[0]["loan_id"], "L001")
            self.assertEqual(
                hist[0]["book_title"],
                "Cơ sở lập trình với Python (Programming Fundamentals with Python)",
            )
            self.assertTrue(hist[0]["is_overdue"])
            self.assertEqual(hist[0]["overdue_days"], 4)
            self.assertEqual(hist[0]["estimated_fine"], 4 * FINE_PER_DAY)

            # Loan history for unknown member returns 404
            self.assertEqual((await client.get("/api/members/DG999/loans")).status_code, 404)

    async def test_reader_portal_request_and_my_loans(self) -> None:
        # Prepare edge-case books: one out of stock (B005) and one soft-deleted (B006)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) "
                "VALUES ('B005', 'Sách Hết Hàng', 'Tác giả A', 'Khác', 2024, 1, 0, 0)"
            )
            conn.execute(
                "INSERT INTO books (book_id, title, author, category, year, total, available, is_deleted) "
                "VALUES ('B006', 'Sách Đã Xóa', 'Tác giả B', 'Khác', 2024, 2, 2, 1)"
            )
            conn.commit()
        finally:
            conn.close()

        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as client:
            self.assertEqual((await self._login(client, "docgia1", "123456")).status_code, 200)

            # Missing book -> 404
            res_missing = await client.post("/api/loans/request", json={"book_id": "NO_BOOK"})
            self.assertEqual(res_missing.status_code, 404)

            # Out-of-stock book -> 400
            res_oos = await client.post("/api/loans/request", json={"book_id": "B005"})
            self.assertEqual(res_oos.status_code, 400)

            # Soft-deleted book -> 400
            res_deleted = await client.post("/api/loans/request", json={"book_id": "B006"})
            self.assertEqual(res_deleted.status_code, 400)

            # Request up to MAX_ACTIVE_LOANS (3) pending loans
            book_ids = ["PFP191", "CSD203", "DBI202"]
            for idx in range(MAX_ACTIVE_LOANS):
                res_req = await client.post(
                    "/api/loans/request",
                    json={"book_id": book_ids[idx % len(book_ids)]},
                )
                self.assertEqual(res_req.status_code, 201)
                loan = res_req.json()
                self.assertEqual(loan["status"], "pending")
                self.assertEqual(loan["member_id"], "DG001")
                self.assertEqual(loan["overdue_days"], 0)
                self.assertEqual(loan["estimated_fine"], 0)
                self.assertTrue(loan["book_title"])

            # Exceeding MAX_ACTIVE_LOANS rejected with 400
            res_limit = await client.post("/api/loans/request", json={"book_id": "HCM202"})
            self.assertEqual(res_limit.status_code, 400)
            self.assertIn("giới hạn", res_limit.json()["detail"].lower())

            # GET /api/loans/my returns all 3 pending loans for DG001
            res_my = await client.get("/api/loans/my")
            self.assertEqual(res_my.status_code, 200)
            my_loans = res_my.json()
            self.assertEqual(len(my_loans), MAX_ACTIVE_LOANS)
            self.assertTrue(all(item["member_id"] == "DG001" for item in my_loans))
            self.assertTrue(all(item["status"] == "pending" for item in my_loans))
            self.assertTrue(all(item["book_title"] for item in my_loans))


if __name__ == "__main__":
    unittest.main()
