"""API and service tests for Loans workflow, Dashboard Stats, CSV export, and Snapshot (Issue #55)."""

from __future__ import annotations

import csv
import io
import os
import pickle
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

from app.config import FINE_PER_DAY, LOAN_DAYS, RENEW_DAYS, SESSION_COOKIE_NAME  # noqa: E402
from app.deps import create_session_token  # noqa: E402
from app.routers.loans import router as loans_router  # noqa: E402
from app.routers.stats import router as stats_router  # noqa: E402
from init_db import SEED_BOOKS, init_database  # noqa: E402


def _build_test_app() -> FastAPI:
    test_app = FastAPI(title="LibraFlow Loans & Reports Test App")
    test_app.include_router(loans_router)
    test_app.include_router(stats_router)
    return test_app


class TestLoansAndReportsAPI(unittest.IsolatedAsyncioTestCase):
    """End-to-end ASGI tests for /api/loans, /api/stats, and /api/reports/*."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.tmp_root = Path(self._tmp_dir.name)
        self.db_path = self.tmp_root / "test_library.db"
        self.export_dir = self.tmp_root / "exports"

        self._prev_db_env = os.environ.get("DATABASE_PATH")
        self._prev_export_env = os.environ.get("EXPORT_DIR")
        os.environ["DATABASE_PATH"] = str(self.db_path)
        os.environ["EXPORT_DIR"] = str(self.export_dir)

        init_database(self.db_path)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO accounts (id, username, password_hash, full_name, role, member_id) "
                "VALUES (5, 'docgia2', 'unused', 'Lê Thảo Vy', 'reader', 'DG002')"
            )
            conn.commit()

        self.librarian_cookie = {
            SESSION_COOKIE_NAME: create_session_token(
                {
                    "id": 2,
                    "username": "minh",
                    "full_name": "Thủ thư Minh",
                    "role": "librarian",
                    "member_id": None,
                }
            )
        }
        self.reader1_cookie = {
            SESSION_COOKIE_NAME: create_session_token(
                {
                    "id": 4,
                    "username": "docgia1",
                    "full_name": "Nguyễn Hoàng Nam",
                    "role": "reader",
                    "member_id": "DG001",
                }
            )
        }
        self.reader2_cookie = {
            SESSION_COOKIE_NAME: create_session_token(
                {
                    "id": 5,
                    "username": "docgia2",
                    "full_name": "Lê Thảo Vy",
                    "role": "reader",
                    "member_id": "DG002",
                }
            )
        }

        self.test_app = _build_test_app()
        self.transport = httpx.ASGITransport(app=self.test_app)

    def tearDown(self) -> None:
        if self._prev_db_env is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self._prev_db_env

        if self._prev_export_env is None:
            os.environ.pop("EXPORT_DIR", None)
        else:
            os.environ["EXPORT_DIR"] = self._prev_export_env

        self._tmp_dir.cleanup()

    def _get_book_available(self, book_id: str) -> int:
        conn = sqlite3.connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT available FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            assert row is not None
            return int(row[0])
        finally:
            conn.close()

    def _insert_loan_row(
        self,
        loan_id: str,
        book_id: str,
        member_id: str,
        borrow_date: str,
        due_date: str,
        status: str,
        return_date: str | None = None,
        renew_count: int = 0,
        fine: int = 0,
    ) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO loans "
                "(loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    loan_id,
                    book_id,
                    member_id,
                    borrow_date,
                    due_date,
                    return_date,
                    renew_count,
                    fine,
                    status,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    async def test_direct_borrow_limits_and_rbac(self) -> None:
        # Unauthenticated blocked with 401
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as anon:
            res_401 = await anon.post(
                "/api/loans", json={"book_id": "PFP191", "member_id": "DG001"}
            )
            self.assertEqual(res_401.status_code, 401)

        # Reader blocked with 403
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.reader1_cookie,
        ) as reader:
            res_403 = await reader.post(
                "/api/loans", json={"book_id": "PFP191", "member_id": "DG001"}
            )
            self.assertEqual(res_403.status_code, 403)

        # Librarian creates 3 direct loans (MAX_ACTIVE_LOANS = 3)
        today = date.today()
        expected_due = (today + timedelta(days=LOAN_DAYS)).isoformat()
        before_avail = self._get_book_available("PFP191")

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            res1 = await client.post(
                "/api/loans",
                json={
                    "book_id": "PFP191",
                    "member_id": "DG001",
                    "borrow_date": today.isoformat(),
                },
            )
            self.assertEqual(res1.status_code, 201)
            loan1 = res1.json()
            self.assertEqual(loan1["status"], "active")
            self.assertEqual(loan1["display_status"], "active")
            self.assertEqual(loan1["due_date"], expected_due)
            self.assertEqual(
                loan1["book_title"],
                "Cơ sở lập trình với Python (Programming Fundamentals with Python)",
            )
            self.assertEqual(loan1["member_name"], "Nguyễn Hoàng Nam")
            self.assertEqual(self._get_book_available("PFP191"), before_avail - 1)

            res2 = await client.post(
                "/api/loans", json={"book_id": "CSD203", "member_id": "DG001"}
            )
            self.assertEqual(res2.status_code, 201)

            res3 = await client.post(
                "/api/loans", json={"book_id": "DBI202", "member_id": "DG001"}
            )
            self.assertEqual(res3.status_code, 201)

            # 4th active loan for DG001 must be rejected
            res4 = await client.post(
                "/api/loans", json={"book_id": "HCM202", "member_id": "DG001"}
            )
            self.assertEqual(res4.status_code, 400)
            self.assertIn("giới hạn", res4.json()["detail"].lower())

            # Unknown book returns 404
            res_404 = await client.post(
                "/api/loans", json={"book_id": "NO_BOOK", "member_id": "DG002"}
            )
            self.assertEqual(res_404.status_code, 404)

    async def test_approve_and_reject_pending_loans(self) -> None:
        today = date.today()
        self._insert_loan_row(
            "L101",
            "CSD203",
            "DG001",
            today.isoformat(),
            (today + timedelta(days=LOAN_DAYS)).isoformat(),
            "pending",
        )
        self._insert_loan_row(
            "L102",
            "DBI202",
            "DG002",
            today.isoformat(),
            (today + timedelta(days=LOAN_DAYS)).isoformat(),
            "pending",
        )
        # Set HCM202 available = 0 and create a pending loan to verify out-of-stock block
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("UPDATE books SET available = 0 WHERE book_id = 'HCM202'")
            conn.commit()
        finally:
            conn.close()
        self._insert_loan_row(
            "L103",
            "HCM202",
            "DG002",
            today.isoformat(),
            (today + timedelta(days=LOAN_DAYS)).isoformat(),
            "pending",
        )

        b002_before = self._get_book_available("CSD203")
        b003_before = self._get_book_available("DBI202")

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Approve L101 -> active, decrements CSD203 available
            res_app = await client.post("/api/loans/L101/approve")
            self.assertEqual(res_app.status_code, 200)
            self.assertEqual(res_app.json()["status"], "active")
            self.assertEqual(self._get_book_available("CSD203"), b002_before - 1)

            # Approving already-active loan fails with 400
            res_app_again = await client.post("/api/loans/L101/approve")
            self.assertEqual(res_app_again.status_code, 400)

            # Approve L103 fails because HCM202 is out of stock
            res_oos = await client.post("/api/loans/L103/approve")
            self.assertEqual(res_oos.status_code, 400)
            self.assertIn("hết bản", res_oos.json()["detail"].lower())

            # Reject L102 -> rejected, DBI202 inventory unchanged
            res_rej = await client.post("/api/loans/L102/reject")
            self.assertEqual(res_rej.status_code, 200)
            self.assertEqual(res_rej.json()["status"], "rejected")
            self.assertEqual(self._get_book_available("DBI202"), b003_before)

            # Rejecting non-pending fails with 400
            res_rej_again = await client.post("/api/loans/L102/reject")
            self.assertEqual(res_rej_again.status_code, 400)

    async def test_renew_rules_and_permissions(self) -> None:
        today = date.today()
        due_ok = today + timedelta(days=5)
        due_past = today - timedelta(days=3)

        self._insert_loan_row(
            "L201",
            "PFP191",
            "DG001",
            (today - timedelta(days=9)).isoformat(),
            due_ok.isoformat(),
            "active",
        )
        self._insert_loan_row(
            "L202",
            "CSD203",
            "DG001",
            (today - timedelta(days=17)).isoformat(),
            due_past.isoformat(),
            "active",
        )

        # Reader2 cannot renew DG001's loan (403)
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.reader2_cookie,
        ) as reader2:
            res_forbidden = await reader2.post("/api/loans/L201/renew")
            self.assertEqual(res_forbidden.status_code, 403)

        # Reader1 can renew own non-overdue loan once (+7 days)
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.reader1_cookie,
        ) as reader1:
            res_renew = await reader1.post("/api/loans/L201/renew")
            self.assertEqual(res_renew.status_code, 200)
            renewed = res_renew.json()
            self.assertEqual(renewed["renew_count"], 1)
            self.assertEqual(
                renewed["due_date"], (due_ok + timedelta(days=RENEW_DAYS)).isoformat()
            )

            # Second renewal blocked (max 1x)
            res_second = await reader1.post("/api/loans/L201/renew")
            self.assertEqual(res_second.status_code, 400)
            self.assertIn("tối đa", res_second.json()["detail"].lower())

        # Overdue loan cannot be renewed even by librarian
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as librarian:
            res_overdue = await librarian.post("/api/loans/L202/renew")
            self.assertEqual(res_overdue.status_code, 400)
            self.assertIn("quá hạn", res_overdue.json()["detail"].lower())

    async def test_return_with_overdue_fine_and_status_filters(self) -> None:
        today = date.today()
        overdue_days = 4
        due_past = today - timedelta(days=overdue_days)
        borrow_past = due_past - timedelta(days=LOAN_DAYS)

        self._insert_loan_row(
            "L301",
            "PFP191",
            "DG001",
            borrow_past.isoformat(),
            due_past.isoformat(),
            "active",
        )
        # Decrement PFP191 available to simulate borrowed copy
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("UPDATE books SET available = available - 1 WHERE book_id = 'PFP191'")
            conn.commit()
        finally:
            conn.close()
        avail_before_return = self._get_book_available("PFP191")

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Filter status=overdue includes L301 with computed overdue_days & estimated_fine
            res_overdue = await client.get("/api/loans", params={"status": "overdue"})
            self.assertEqual(res_overdue.status_code, 200)
            overdue_list = res_overdue.json()
            self.assertEqual(len(overdue_list), 1)
            self.assertEqual(overdue_list[0]["loan_id"], "L301")
            self.assertEqual(overdue_list[0]["display_status"], "overdue")
            self.assertTrue(overdue_list[0]["is_overdue"])
            self.assertEqual(overdue_list[0]["overdue_days"], overdue_days)
            self.assertEqual(
                overdue_list[0]["estimated_fine"], overdue_days * FINE_PER_DAY
            )

            # Return L301 today -> fine = 4 * 5000 = 20000, available incremented
            res_ret = await client.post(
                "/api/loans/L301/return",
                json={"return_date": today.isoformat()},
            )
            self.assertEqual(res_ret.status_code, 200)
            returned = res_ret.json()
            self.assertEqual(returned["status"], "returned")
            self.assertEqual(returned["display_status"], "returned")
            self.assertEqual(returned["return_date"], today.isoformat())
            self.assertEqual(returned["fine"], overdue_days * FINE_PER_DAY)
            self.assertEqual(self._get_book_available("PFP191"), avail_before_return + 1)

            # Returning already-returned loan fails with 400
            res_ret_again = await client.post("/api/loans/L301/return")
            self.assertEqual(res_ret_again.status_code, 400)

    async def test_stats_csv_export_and_snapshot(self) -> None:
        today = date.today()
        # 1 overdue active loan (3 days overdue -> 15000 estimated_fine)
        self._insert_loan_row(
            "L401",
            "PFP191",
            "DG001",
            (today - timedelta(days=17)).isoformat(),
            (today - timedelta(days=3)).isoformat(),
            "active",
        )
        # 1 pending loan
        self._insert_loan_row(
            "L402",
            "CSD203",
            "DG002",
            today.isoformat(),
            (today + timedelta(days=14)).isoformat(),
            "pending",
        )
        # 1 returned loan with 10000 collected fine
        self._insert_loan_row(
            "L403",
            "DBI202",
            "DG001",
            (today - timedelta(days=20)).isoformat(),
            (today - timedelta(days=6)).isoformat(),
            "returned",
            return_date=(today - timedelta(days=4)).isoformat(),
            fine=10000,
        )

        # Reader blocked from stats/reports
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.reader1_cookie,
        ) as reader:
            self.assertEqual((await reader.get("/api/stats")).status_code, 403)
            self.assertEqual((await reader.get("/api/reports/export.csv")).status_code, 403)
            self.assertEqual((await reader.post("/api/reports/snapshot")).status_code, 403)

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # 1. Dashboard stats
            res_stats = await client.get("/api/stats")
            self.assertEqual(res_stats.status_code, 200)
            stats = res_stats.json()
            expected_total_books = len(SEED_BOOKS)
            expected_total_copies = sum(b[5] for b in SEED_BOOKS)
            expected_available_copies = sum(b[6] for b in SEED_BOOKS)
            expected_categories = len({b[3] for b in SEED_BOOKS})
            self.assertEqual(stats["total_books"], expected_total_books)
            self.assertEqual(stats["total_copies"], expected_total_copies)
            self.assertEqual(stats["available_copies"], expected_available_copies)
            self.assertEqual(stats["total_members"], 2)
            self.assertEqual(stats["active_loans"], 1)
            self.assertEqual(stats["pending_loans"], 1)
            self.assertEqual(stats["overdue_loans"], 1)
            self.assertEqual(stats["collected_fine"], 10000)
            self.assertEqual(stats["estimated_fine"], 3 * FINE_PER_DAY)
            self.assertTrue(len(stats["daily_trends"]) >= 2)
            self.assertEqual(len(stats["categories"]), expected_categories)

            # 2. CSV Export (UTF-8-BOM)
            res_csv = await client.get("/api/reports/export.csv")
            self.assertEqual(res_csv.status_code, 200)
            self.assertIn("text/csv", res_csv.headers.get("content-type", ""))
            raw_bytes = res_csv.content
            self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))
            csv_text = raw_bytes.decode("utf-8-sig")
            parsed_rows = list(csv.DictReader(io.StringIO(csv_text)))
            self.assertEqual(len(parsed_rows), 3)
            loan_ids = {r["loan_id"] for r in parsed_rows}
            self.assertEqual(loan_ids, {"L401", "L402", "L403"})

            # 3. Snapshot (.txt & .dat) — returns relative filenames (no server path leak)
            res_snap = await client.post("/api/reports/snapshot")
            self.assertEqual(res_snap.status_code, 200)
            snap = res_snap.json()
            self.assertEqual(snap["books_file"], "books.txt")
            self.assertEqual(snap["loans_file"], "loans.dat")
            books_file = self.export_dir / snap["books_file"]
            loans_file = self.export_dir / snap["loans_file"]
            self.assertTrue(books_file.is_file())
            self.assertTrue(loans_file.is_file())

            books_content = books_file.read_text(encoding="utf-8")
            self.assertIn("Cơ sở lập trình với Python", books_content)
            self.assertIn("Nhập môn Hệ cơ sở dữ liệu", books_content)

            with loans_file.open("rb") as handle:
                loans_data = pickle.load(handle)
            self.assertIsInstance(loans_data, list)
            self.assertEqual(len(loans_data), 3)
            self.assertEqual([item["loan_id"] for item in loans_data], ["L401", "L402", "L403"])

    async def test_early_return_and_invalid_return_date(self) -> None:
        today = date.today()
        borrow_day = today - timedelta(days=2)
        due_day = borrow_day + timedelta(days=LOAN_DAYS)

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            b002_before = self._get_book_available("CSD203")
            res_create = await client.post(
                "/api/loans",
                json={
                    "book_id": "CSD203",
                    "member_id": "DG001",
                    "borrow_date": borrow_day.isoformat(),
                },
            )
            self.assertEqual(res_create.status_code, 201)
            loan_id = res_create.json()["loan_id"]
            self.assertEqual(res_create.json()["due_date"], due_day.isoformat())
            self.assertEqual(self._get_book_available("CSD203"), b002_before - 1)

            # Reject return date earlier than borrow_date
            res_invalid = await client.post(
                f"/api/loans/{loan_id}/return",
                json={"return_date": (borrow_day - timedelta(days=1)).isoformat()},
            )
            self.assertEqual(res_invalid.status_code, 400)
            self.assertIn("nhỏ hơn ngày mượn", res_invalid.json()["detail"].lower())

            # Early termination before due_date -> fine = 0, inventory restored
            res_early = await client.post(
                f"/api/loans/{loan_id}/return",
                json={"return_date": today.isoformat()},
            )
            self.assertEqual(res_early.status_code, 200)
            data = res_early.json()
            self.assertEqual(data["status"], "returned")
            self.assertEqual(data["return_date"], today.isoformat())
            self.assertEqual(data["fine"], 0)
            self.assertEqual(self._get_book_available("CSD203"), b002_before)

    async def test_overdue_email_reminders_single_and_bulk(self) -> None:
        today = date.today()
        # Add a member with non-email contact (phone number only)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT INTO members (member_id, name, contact, is_deleted) VALUES (?, ?, ?, 0)",
                ("DG003", "Phạm Minh Khoa", "0909123456"),
            )
            conn.commit()
        finally:
            conn.close()

        # L501: overdue 5 days, valid email (nam.nh@example.com)
        self._insert_loan_row(
            "L501",
            "PFP191",
            "DG001",
            (today - timedelta(days=19)).isoformat(),
            (today - timedelta(days=5)).isoformat(),
            "active",
        )
        # L502: active but NOT overdue
        self._insert_loan_row(
            "L502",
            "CSD203",
            "DG002",
            today.isoformat(),
            (today + timedelta(days=14)).isoformat(),
            "active",
        )
        # L503: overdue 2 days, phone-only contact (should fail single & skip in bulk)
        self._insert_loan_row(
            "L503",
            "DBI202",
            "DG003",
            (today - timedelta(days=16)).isoformat(),
            (today - timedelta(days=2)).isoformat(),
            "active",
        )

        # Ensure SMTP is unset so test runs deterministically in console mode
        prev_smtp_user = os.environ.pop("SMTP_USER", None)
        prev_smtp_pass = os.environ.pop("SMTP_PASSWORD", None)
        try:
            # Reader blocked with 403
            async with httpx.AsyncClient(
                transport=self.transport,
                base_url="http://testserver",
                cookies=self.reader1_cookie,
            ) as reader:
                self.assertEqual((await reader.post("/api/loans/L501/remind")).status_code, 403)
                self.assertEqual((await reader.post("/api/loans/remind-overdue")).status_code, 403)

            async with httpx.AsyncClient(
                transport=self.transport,
                base_url="http://testserver",
                cookies=self.librarian_cookie,
            ) as client:
                # Non-overdue loan rejected with 400
                res_not_overdue = await client.post("/api/loans/L502/remind")
                self.assertEqual(res_not_overdue.status_code, 400)
                self.assertIn("quá hạn", res_not_overdue.json()["detail"].lower())

                # Member without email rejected with 400
                res_no_email = await client.post("/api/loans/L503/remind")
                self.assertEqual(res_no_email.status_code, 400)
                self.assertIn("email", res_no_email.json()["detail"].lower())

                # Unknown loan returns 404
                res_404 = await client.post("/api/loans/L999/remind")
                self.assertEqual(res_404.status_code, 404)

                # Valid overdue loan reminder succeeds and records last_reminded_at
                res_ok = await client.post(
                    "/api/loans/L501/remind",
                    json={"note": "Mang sách tới Quầy Tầng 1 trước 17h."},
                )
                self.assertEqual(res_ok.status_code, 200)
                body = res_ok.json()
                self.assertEqual(body["loan_id"], "L501")
                self.assertEqual(body["recipient_email"], "nam.nh@example.com")
                self.assertEqual(body["overdue_days"], 5)
                self.assertEqual(body["estimated_fine"], 5 * FINE_PER_DAY)
                self.assertEqual(body["delivery"], "console")
                self.assertTrue(bool(body["reminded_at"]))

                # GET /api/loans?status=overdue now includes member_email & last_reminded_at
                res_list = await client.get("/api/loans", params={"status": "overdue"})
                self.assertEqual(res_list.status_code, 200)
                by_id = {item["loan_id"]: item for item in res_list.json()}
                self.assertEqual(by_id["L501"]["member_email"], "nam.nh@example.com")
                self.assertEqual(by_id["L501"]["last_reminded_at"], body["reminded_at"])
                self.assertIsNone(by_id["L503"]["member_email"])

                # Bulk reminder sends L501 and skips L503 gracefully
                res_bulk = await client.post(
                    "/api/loans/remind-overdue",
                    json={"note": "Nhắc hạn định kỳ cuối tuần."},
                )
                self.assertEqual(res_bulk.status_code, 200)
                bulk = res_bulk.json()
                self.assertEqual(bulk["total_overdue"], 2)
                self.assertEqual(bulk["sent_count"], 1)
                self.assertEqual(bulk["skipped_count"], 1)
                self.assertEqual(bulk["delivery"], "console")
                self.assertEqual(bulk["results"][0]["loan_id"], "L501")
                self.assertEqual(bulk["skipped"][0]["loan_id"], "L503")
        finally:
            if prev_smtp_user is not None:
                os.environ["SMTP_USER"] = prev_smtp_user
            if prev_smtp_pass is not None:
                os.environ["SMTP_PASSWORD"] = prev_smtp_pass


if __name__ == "__main__":
    unittest.main()
