"""API and service tests for health check and Book management endpoints (Issue #55)."""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import SESSION_COOKIE_NAME  # noqa: E402
from app.db import get_connection  # noqa: E402
from app.deps import create_session_token  # noqa: E402
from app.main import app  # noqa: E402
from init_db import SEED_BOOKS, init_database  # noqa: E402


class TestBooksAPI(unittest.IsolatedAsyncioTestCase):
    """End-to-end ASGI tests for /api/health and /api/books using an isolated SQLite DB."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "test_library.db"
        self._prev_db_env = os.environ.get("DATABASE_PATH")
        os.environ["DATABASE_PATH"] = str(self.db_path)
        init_database(self.db_path)

        self.librarian_cookie = {
            SESSION_COOKIE_NAME: create_session_token(
                {
                    "id": 1,
                    "username": "admin",
                    "full_name": "Thủ thư Tùng",
                    "role": "librarian",
                    "member_id": None,
                }
            )
        }
        self.reader_cookie = {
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
        self.transport = httpx.ASGITransport(app=app)

    def tearDown(self) -> None:
        if self._prev_db_env is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = self._prev_db_env
        self._tmp_dir.cleanup()

    async def test_health_endpoint(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as client:
            res = await client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["database"], "connected")

    async def test_list_books_search_filter_and_sort(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Default list returns all 43 seeded FPT Applied Data Science subjects
            res_all = await client.get("/api/books")
            self.assertEqual(res_all.status_code, 200)
            books = res_all.json()
            self.assertEqual(len(books), 43)
            self.assertEqual(len(books), len(SEED_BOOKS))

            # Search by keyword
            res_q = await client.get("/api/books", params={"q": "DBI202"})
            self.assertEqual(res_q.status_code, 200)
            self.assertEqual([b["book_id"] for b in res_q.json()], ["DBI202"])

            # Filter by category
            res_cat = await client.get(
                "/api/books", params={"category": "Toán học & Thống kê Dữ liệu"}
            )
            self.assertEqual(res_cat.status_code, 200)
            self.assertEqual(len(res_cat.json()), 6)
            self.assertIn("MAS291", [b["book_id"] for b in res_cat.json()])

            # Sort by year descending
            res_sort = await client.get(
                "/api/books", params={"sort_by": "year", "order": "desc"}
            )
            self.assertEqual(res_sort.status_code, 200)
            years = [b["year"] for b in res_sort.json()]
            self.assertEqual(years, sorted(years, reverse=True))

            # Invalid sort column rejected
            res_bad = await client.get("/api/books", params={"sort_by": "drop_table"})
            self.assertEqual(res_bad.status_code, 400)

            # Create a book with available=0 and test only_available filter
            res_create = await client.post(
                "/api/books",
                json={
                    "book_id": "B099",
                    "title": "Sách Hết Bản",
                    "author": "Tác giả X",
                    "category": "Khác",
                    "year": 2024,
                    "total": 2,
                    "available": 0,
                },
            )
            self.assertEqual(res_create.status_code, 201)

            res_avail = await client.get("/api/books", params={"only_available": "true"})
            self.assertEqual(res_avail.status_code, 200)
            avail_ids = [b["book_id"] for b in res_avail.json()]
            self.assertNotIn("B099", avail_ids)

    async def test_crud_duplicate_and_rbac(self) -> None:
        payload = {
            "book_id": "B005",
            "title": "Designing Data-Intensive Applications",
            "author": "Martin Kleppmann",
            "category": "Công nghệ thông tin",
            "year": 2017,
            "total": 5,
        }
        # Unauthenticated request blocked with 401
        async with httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        ) as anon_client:
            res_unauth = await anon_client.post("/api/books", json=payload)
            self.assertEqual(res_unauth.status_code, 401)

        # Reader role blocked with 403
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.reader_cookie,
        ) as reader_client:
            res_reader = await reader_client.post("/api/books", json=payload)
            self.assertEqual(res_reader.status_code, 403)

        # Librarian CRUD
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            res_create = await client.post("/api/books", json=payload)
            self.assertEqual(res_create.status_code, 201)
            created = res_create.json()
            self.assertEqual(created["book_id"], "B005")
            self.assertEqual(created["available"], 5)
            self.assertFalse(created["is_deleted"])

            # Duplicate book_id rejected with 400
            res_dup = await client.post("/api/books", json=payload)
            self.assertEqual(res_dup.status_code, 400)

            # Update book
            res_upd = await client.put(
                "/api/books/B005",
                json={"title": "DDIA (2nd Ed)", "total": 8, "available": 7},
            )
            self.assertEqual(res_upd.status_code, 200)
            updated = res_upd.json()
            self.assertEqual(updated["title"], "DDIA (2nd Ed)")
            self.assertEqual(updated["total"], 8)
            self.assertEqual(updated["available"], 7)

            # Updating unknown book returns 404
            res_404 = await client.put(
                "/api/books/NO_SUCH_BOOK",
                json={"title": "Ghost"},
            )
            self.assertEqual(res_404.status_code, 404)

    async def test_soft_delete_active_loan_block_and_restore(self) -> None:
        # Insert an active loan for PFP191 directly in isolated test DB
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
                ("L001", "PFP191", "DG001", "2026-12-01", "2026-12-15"),
            )
            conn.commit()
        finally:
            conn.close()

        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Soft-delete blocked because PFP191 has an active loan
            res_blocked = await client.delete("/api/books/PFP191")
            self.assertEqual(res_blocked.status_code, 400)
            self.assertIn("phiếu mượn", res_blocked.json()["detail"].lower())

            # Soft-delete succeeds for HCM202 (no active loans)
            res_del = await client.delete("/api/books/HCM202")
            self.assertEqual(res_del.status_code, 200)
            self.assertTrue(res_del.json()["book"]["is_deleted"])

            # HCM202 hidden from active list, visible in deleted=true list
            active_ids = [
                b["book_id"] for b in (await client.get("/api/books")).json()
            ]
            trash_ids = [
                b["book_id"]
                for b in (
                    await client.get("/api/books", params={"deleted": "true"})
                ).json()
            ]
            self.assertNotIn("HCM202", active_ids)
            self.assertIn("HCM202", trash_ids)

            # Restore HCM202
            res_restore = await client.post("/api/books/HCM202/restore")
            self.assertEqual(res_restore.status_code, 200)
            self.assertFalse(res_restore.json()["book"]["is_deleted"])

            # Restoring already-active book returns 400
            res_restore_again = await client.post("/api/books/HCM202/restore")
            self.assertEqual(res_restore_again.status_code, 400)

            # HCM202 back in active list
            active_ids_after = [
                b["book_id"] for b in (await client.get("/api/books")).json()
            ]
            self.assertIn("HCM202", active_ids_after)

    async def test_vietnamese_unicode_case_insensitive_search(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Lowercase query matches capitalized Vietnamese title in DBI202
            res_cat_q = await client.get("/api/books", params={"q": "cơ sở dữ liệu"})
            self.assertEqual(res_cat_q.status_code, 200)
            self.assertIn("DBI202", [b["book_id"] for b in res_cat_q.json()])

            # Lowercase query matches capitalized Vietnamese title in PFP191
            res_title_q = await client.get("/api/books", params={"q": "lập trình với python"})
            self.assertEqual(res_title_q.status_code, 200)
            self.assertEqual(
                [b["book_id"] for b in res_title_q.json()],
                ["PFP191"],
            )

            # Lowercase category filter matches capitalized Vietnamese category
            res_cat_filter = await client.get(
                "/api/books", params={"category": "toán học & thống kê dữ liệu"}
            )
            self.assertEqual(res_cat_filter.status_code, 200)
            self.assertEqual(len(res_cat_filter.json()), 6)
            self.assertIn("MAI391", [b["book_id"] for b in res_cat_filter.json()])

            # Create book with Vietnamese Đ/đ character and search lowercase
            res_create = await client.post(
                "/api/books",
                json={
                    "book_id": "B010",
                    "title": "Đắc Nhân Tâm",
                    "author": "Dale Carnegie",
                    "category": "Kỹ năng sống",
                    "year": 2020,
                    "total": 4,
                },
            )
            self.assertEqual(res_create.status_code, 201)

            res_d = await client.get("/api/books", params={"q": "đắc nhân"})
            self.assertEqual(res_d.status_code, 200)
            self.assertEqual([b["book_id"] for b in res_d.json()], ["B010"])

    async def test_case_insensitive_duplicate_book_id_rejection(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Lowercase duplicate of existing active PFP191 rejected with 400
            res_dup_active = await client.post(
                "/api/books",
                json={
                    "book_id": "pfp191",
                    "title": "Trùng Mã",
                    "author": "Tác giả",
                    "category": "Khác",
                    "year": 2024,
                    "total": 1,
                },
            )
            self.assertEqual(res_dup_active.status_code, 400)

            # Soft-delete HCM202, then both exact-case and lowercase duplicates return 400
            res_del = await client.delete("/api/books/HCM202")
            self.assertEqual(res_del.status_code, 200)

            for dup_id in ("HCM202", "hcm202"):
                res_dup_deleted = await client.post(
                    "/api/books",
                    json={
                        "book_id": dup_id,
                        "title": "Trùng Sách Đã Xóa",
                        "author": "Tác giả",
                        "category": "Khác",
                        "year": 2024,
                        "total": 2,
                    },
                )
                self.assertEqual(res_dup_deleted.status_code, 400)

    async def test_get_single_book_lookup(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            res_ok = await client.get("/api/books/PFP191")
            self.assertEqual(res_ok.status_code, 200)
            body = res_ok.json()
            self.assertEqual(body["book_id"], "PFP191")
            self.assertEqual(
                body["title"],
                "Cơ sở lập trình với Python (Programming Fundamentals with Python)",
            )
            self.assertIn("total", body)
            self.assertIn("available", body)
            self.assertFalse(body["is_deleted"])

            # Case-insensitive single-book lookup matches canonical PFP191
            res_ci = await client.get("/api/books/pfp191")
            self.assertEqual(res_ci.status_code, 200)
            self.assertEqual(res_ci.json()["book_id"], "PFP191")

            res_404 = await client.get("/api/books/NO_SUCH_BOOK")
            self.assertEqual(res_404.status_code, 404)

    async def test_update_invariants_soft_deleted_and_borrowed_count(self) -> None:
        async with httpx.AsyncClient(
            transport=self.transport,
            base_url="http://testserver",
            cookies=self.librarian_cookie,
        ) as client:
            # Soft-delete HCM202, then updating it must return 400
            res_del = await client.delete("/api/books/HCM202")
            self.assertEqual(res_del.status_code, 200)
            res_upd_deleted = await client.put(
                "/api/books/HCM202",
                json={"title": "Không Được Sửa"},
            )
            self.assertEqual(res_upd_deleted.status_code, 400)

            # Create book with total=3, available=1 (borrowed=2); updating total=1 returns 400
            res_create = await client.post(
                "/api/books",
                json={
                    "book_id": "B020",
                    "title": "Sách Đang Mượn",
                    "author": "Tác giả Y",
                    "category": "Khoa học",
                    "year": 2023,
                    "total": 3,
                    "available": 1,
                },
            )
            self.assertEqual(res_create.status_code, 201)

            res_upd_total = await client.put(
                "/api/books/B020",
                json={"total": 1},
            )
            self.assertEqual(res_upd_total.status_code, 400)

            # Explicit available cannot exceed total - active_loans
            conn = sqlite3.connect(self.db_path)
            try:
                conn.execute("PRAGMA foreign_keys = ON;")
                conn.execute(
                    "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                    "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
                    ("L020", "B020", "DG001", "2026-12-01", "2026-12-15"),
                )
                conn.execute(
                    "INSERT INTO loans (loan_id, book_id, member_id, borrow_date, due_date, return_date, renew_count, fine, status) "
                    "VALUES (?, ?, ?, ?, ?, NULL, 0, 0, 'active')",
                    ("L021", "B020", "DG002", "2026-12-02", "2026-12-16"),
                )
                conn.commit()
            finally:
                conn.close()

            res_upd_avail = await client.put(
                "/api/books/B020",
                json={"total": 3, "available": 3},
            )
            self.assertEqual(res_upd_avail.status_code, 400)

    def test_db_connection_pragmas_and_vn_lower(self) -> None:
        with get_connection(self.db_path) as conn:
            fk = conn.execute("PRAGMA foreign_keys;").fetchone()
            self.assertIsNotNone(fk)
            self.assertEqual(fk[0], 1)

            row = conn.execute("SELECT vn_lower(?)", ("Đắc Nhân Tâm",)).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "đắc nhân tâm")


if __name__ == "__main__":
    unittest.main()
