import hashlib
import hmac
import secrets

from models import Account


_HASH_VERSION = "pbkdf2_sha256"
_ITERATIONS = 600_000
_SALT_BYTES = 16
_DIGEST_BYTES = 32


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Mật khẩu không được để trống.")

    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _ITERATIONS,
        dklen=_DIGEST_BYTES,
    )
    return f"{_HASH_VERSION}${_ITERATIONS}${salt.hex()}${digest.hex()}"


def _parse_password_hash(password_hash: str) -> tuple[int, bytes, bytes] | None:
    components = password_hash.split("$")
    if len(components) != 4 or components[0] != _HASH_VERSION:
        return None

    iterations_text, salt_hex, digest_hex = components[1:]
    if not iterations_text.isascii() or not iterations_text.isdigit():
        return None
    if len(salt_hex) != _SALT_BYTES * 2 or len(digest_hex) != _DIGEST_BYTES * 2:
        return None

    try:
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except ValueError:
        return None

    if (
        iterations < _ITERATIONS
        or len(salt) != _SALT_BYTES
        or len(expected_digest) != _DIGEST_BYTES
    ):
        return None
    return iterations, salt, expected_digest


def check_login(accounts: list[Account], username: str, password: str) -> bool:
    if not username or not password:
        return False

    for account in accounts:
        if account.username != username:
            continue

        parsed_hash = _parse_password_hash(account.password_hash)
        if parsed_hash is None:
            return False

        iterations, salt, expected_digest = parsed_hash
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
            dklen=_DIGEST_BYTES,
        )
        return hmac.compare_digest(actual_digest, expected_digest)
    return False
