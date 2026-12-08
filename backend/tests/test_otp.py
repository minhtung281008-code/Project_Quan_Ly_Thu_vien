"""Tests for Gmail OTP registration and email / OTP login."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import httpx
from fastapi import FastAPI

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import SESSION_COOKIE_NAME  # noqa: E402
from app.routers import auth  # noqa: E402
from app.services import otp_service  # noqa: E402
from init_db import init_database  # noqa: E402

REGISTER_BODY = {
    "username": "otp_user",
    "password": "secret123",
    "full_name": "Nguyễn Gmail",
    "email": "Otp.User@gmail.com",
}


class TestEmailOtp(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "otp.db"
        self._saved = {k: os.environ.get(k) for k in ("DATABASE_PATH", "OTP_REQUIRED", "SMTP_USER", "SMTP_PASSWORD")}
        os.environ["DATABASE_PATH"] = str(self.db_path)
        os.environ.pop("OTP_REQUIRED", None)
        os.environ.pop("SMTP_USER", None)
        os.environ.pop("SMTP_PASSWORD", None)
        init_database(self.db_path)

        app = FastAPI()
        app.include_router(auth.router)
        self.transport = httpx.ASGITransport(app=app)

        self.sent: list[tuple[str, str, str]] = []

        def fake_send(to_email: str, code: str, purpose: str, ttl_minutes: int) -> str:
            self.sent.append((to_email, code, purpose))
            return "console"

        self._patch = mock.patch("app.services.mail_service.send_otp_email", side_effect=fake_send)
        self._patch.start()

    def tearDown(self) -> None:
        self._patch.stop()
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=self.transport, base_url="http://testserver")

    async def test_direct_register_blocked_when_otp_required(self) -> None:
        async with self._client() as client:
            res = await client.post(
                "/api/auth/register",
                json={"username": "x_user", "password": "secret123", "full_name": "X", "contact": "x@gmail.com"},
            )
            self.assertEqual(res.status_code, 403)

    async def test_register_with_otp_then_login_by_email_and_otp(self) -> None:
        async with self._client() as client:
            res = await client.post("/api/auth/register/request-otp", json=REGISTER_BODY)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(len(self.sent), 1)
            email, code, purpose = self.sent[0]
            self.assertNotIn(code, res.text)  # the OTP is never returned to the client
            self.assertEqual(email, "otp.user@gmail.com")
            self.assertEqual(purpose, "register")
            self.assertRegex(code, r"^\d{6}$")

            # Wrong code is rejected and does not create an account
            wrong = "000000" if code != "000000" else "111111"
            bad = await client.post("/api/auth/register/verify-otp", json={"email": REGISTER_BODY["email"], "otp": wrong})
            self.assertEqual(bad.status_code, 400)
            unauth = await client.get("/api/auth/me")
            self.assertEqual(unauth.status_code, 401)

            ok = await client.post("/api/auth/register/verify-otp", json={"email": REGISTER_BODY["email"], "otp": code})
            self.assertEqual(ok.status_code, 201)
            self.assertEqual(ok.json()["role"], "reader")
            self.assertIn(SESSION_COOKIE_NAME, ok.cookies)

            # Code is single-use
            again = await client.post("/api/auth/register/verify-otp", json={"email": REGISTER_BODY["email"], "otp": code})
            self.assertEqual(again.status_code, 400)

            await client.post("/api/auth/logout")

            # Login with Gmail address + password
            by_email = await client.post(
                "/api/auth/login",
                json={"username": "OTP.user@gmail.com", "password": "secret123"},
            )
            self.assertEqual(by_email.status_code, 200)
            self.assertEqual(by_email.json()["username"], "otp_user")
            await client.post("/api/auth/logout")

            # Passwordless login with emailed OTP
            self.sent.clear()
            req = await client.post("/api/auth/login/request-otp", json={"email": "otp.user@gmail.com"})
            self.assertEqual(req.status_code, 200)
            self.assertEqual(len(self.sent), 1)
            login_code = self.sent[0][1]
            self.assertEqual(self.sent[0][2], "login")
            done = await client.post(
                "/api/auth/login/verify-otp",
                json={"email": "otp.user@gmail.com", "otp": login_code},
            )
            self.assertEqual(done.status_code, 200)
            self.assertEqual(done.json()["username"], "otp_user")

    async def test_duplicate_email_and_unknown_login_email(self) -> None:
        async with self._client() as client:
            await client.post("/api/auth/register/request-otp", json=REGISTER_BODY)
            code = self.sent[0][1]
            await client.post("/api/auth/register/verify-otp", json={"email": REGISTER_BODY["email"], "otp": code})

            dup = await client.post(
                "/api/auth/register/request-otp",
                json={**REGISTER_BODY, "username": "another_user"},
            )
            self.assertEqual(dup.status_code, 400)

            self.sent.clear()
            ghost = await client.post("/api/auth/login/request-otp", json={"email": "ghost@gmail.com"})
            self.assertEqual(ghost.status_code, 200)  # generic reply, no enumeration
            self.assertEqual(self.sent, [])

            bad_email = await client.post("/api/auth/login/request-otp", json={"email": "not-an-email"})
            self.assertEqual(bad_email.status_code, 400)

    async def test_resend_cooldown_and_attempt_limit(self) -> None:
        async with self._client() as client:
            first = await client.post("/api/auth/register/request-otp", json=REGISTER_BODY)
            self.assertEqual(first.status_code, 200)
            second = await client.post("/api/auth/register/request-otp", json=REGISTER_BODY)
            self.assertEqual(second.status_code, 429)

            real = self.sent[0][1]
            wrong = "000000" if real != "000000" else "111111"
            for _ in range(otp_service.OTP_MAX_ATTEMPTS):
                res = await client.post(
                    "/api/auth/register/verify-otp",
                    json={"email": REGISTER_BODY["email"], "otp": wrong},
                )
                self.assertEqual(res.status_code, 400)
            locked = await client.post(
                "/api/auth/register/verify-otp",
                json={"email": REGISTER_BODY["email"], "otp": real},
            )
            self.assertEqual(locked.status_code, 400)

    async def test_expired_otp_rejected(self) -> None:
        async with self._client() as client:
            await client.post("/api/auth/register/request-otp", json=REGISTER_BODY)
            code = self.sent[0][1]
            with mock.patch("app.services.otp_service.time.time", return_value=10**10):
                res = await client.post(
                    "/api/auth/register/verify-otp",
                    json={"email": REGISTER_BODY["email"], "otp": code},
                )
            self.assertEqual(res.status_code, 400)
            self.assertIn("hết hạn", res.json()["detail"])


if __name__ == "__main__":
    unittest.main()
