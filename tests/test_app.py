"""Bộ kiểm thử tự động cho LibraFlow (Backend + FastAPI API + Storage)."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import httpx

from app import be_book_storage, be_loan_storage, config
from app.main import app


class LibraFlowTestCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        root = Path(self.tmp_dir.name)
        self.books_path = root / "books.txt"
        self.accounts_path = root / "accounts.txt"
        self.loans_path = root / "loans.dat"

        be_book_storage.ensure_demo_accounts(self.accounts_path)
        be_book_storage.ensure_sample_books(self.books_path)
        be_loan_storage.ensure_sample_loans(self.loans_path)

        self.patches = [
            patch.object(config, "BOOKS_PATH", self.books_path),
            patch.object(config, "ACCOUNTS_PATH", self.accounts_path),
            patch.object(config, "LOANS_PATH", self.loans_path),
        ]
        for p in self.patches:
            p.start()

        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(
            transport=self.transport, base_url="http://testserver"
        )

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        for p in reversed(self.patches):
            p.stop()
        self.tmp_dir.cleanup()

    async def _login(self, username: str = "admin", password: str = "123456") -> None:
        res = await self.client.post(
            "/api/auth/login", json={"username": username, "password": password}
        )
        self.assertEqual(res.status_code, 200)

    async def test_index_and_auth_guard(self) -> None:
        home = await self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("LibraFlow", home.text)

        unauth = await self.client.get("/api/books")
        self.assertEqual(unauth.status_code, 401)

        bad_login = await self.client.post(
            "/api/auth/login", json={"username": "admin", "password": "wrong"}
        )
        self.assertEqual(bad_login.status_code, 401)

        await self._login()
        me = await self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["username"], "admin")

    async def test_book_crud_search_sort_and_soft_delete(self) -> None:
        await self._login()

        created = await self.client.post(
            "/api/books",
            json={
                "book_id": "b099",
                "title": "Giải tích 1",
                "author": "Lê Minh",
                "category": "Toán học",
                "year": 2024,
                "total": 3,
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["book_id"], "B099")

        dup = await self.client.post(
            "/api/books",
            json={
                "book_id": "B099",
                "title": "Trùng",
                "author": "Ai đó",
                "category": "Khác",
                "year": 2024,
                "total": 1,
            },
        )
        self.assertEqual(dup.status_code, 400)

        updated = await self.client.put(
            "/api/books/B099",
            json={
                "title": "Giải tích 1 (Tái bản)",
                "author": "Lê Minh",
                "category": "Toán học",
                "year": 2025,
                "total": 5,
            },
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["available"], 5)

        searched = await self.client.get("/api/books?q=Giải+tích&sort_by=year&order=desc")
        self.assertEqual(searched.status_code, 200)
        self.assertEqual(len(searched.json()), 1)

        deleted = await self.client.delete("/api/books/B099")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()["is_deleted"], 1)

        active_after = await self.client.get("/api/books?q=B099")
        self.assertEqual(active_after.json(), [])

        trash = await self.client.get("/api/books?deleted=true")
        self.assertTrue(any(b["book_id"] == "B099" for b in trash.json()))

        restored = await self.client.post("/api/books/B099/restore")
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(restored.json()["is_deleted"], 0)

    async def test_borrow_return_overdue_fine_and_persistence(self) -> None:
        await self._login()

        borrow_day = date.today() - timedelta(days=20)
        res = await self.client.post(
            "/api/loans",
            json={
                "book_id": "B003",
                "reader_name": "SV010 - Phạm An",
                "borrow_date": borrow_day.isoformat(),
            },
        )
        self.assertEqual(res.status_code, 201)
        loan_id = res.json()["loan_id"]

        blocked_del = await self.client.delete("/api/books/B003")
        self.assertEqual(blocked_del.status_code, 400)

        ret = await self.client.post(f"/api/loans/{loan_id}/return", json={})
        self.assertEqual(ret.status_code, 200)
        self.assertEqual(ret.json()["fine"], 30000)

        ret_again = await self.client.post(f"/api/loans/{loan_id}/return", json={})
        self.assertEqual(ret_again.status_code, 400)

        reloaded_books = be_book_storage.load_books(self.books_path)
        b003 = next(b for b in reloaded_books if b.book_id == "B003")
        self.assertEqual(b003.available, b003.total)

        reloaded_loans = be_loan_storage.load_loans(self.loans_path)
        pm = next(l for l in reloaded_loans if l.loan_id == loan_id)
        self.assertEqual(pm.fine, 30000)


if __name__ == "__main__":
    unittest.main()
