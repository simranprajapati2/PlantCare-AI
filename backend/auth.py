"""
Lightweight PBKDF2 password-hashed user authentication stored in data/users.json.
Pre-seeds a ready-to-use demo farmer account: farmer@plantcare.ai / farmer123
"""

import hashlib
import hmac
import json
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USERS_FILE = ROOT / "data" / "users.json"
_MEM_USERS: dict[str, dict] | None = None


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return salt, digest


def _default_seed() -> dict[str, dict]:
    salt, digest = _hash_password("farmer123")
    return {
        "farmer@plantcare.ai": {
            "name": "Demo Farmer",
            "email": "farmer@plantcare.ai",
            "role": "Grower",
            "salt": salt,
            "password_hash": digest,
        }
    }


def _load_users() -> dict[str, dict]:
    global _MEM_USERS
    if USERS_FILE.exists():
        _MEM_USERS = json.loads(USERS_FILE.read_text(encoding="utf-8"))
        return _MEM_USERS

    if _MEM_USERS is None:
        _MEM_USERS = _default_seed()
        try:
            USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
            USERS_FILE.write_text(json.dumps(_MEM_USERS, indent=2), encoding="utf-8")
        except OSError:
            pass
    return _MEM_USERS


def _save_users(users: dict[str, dict]) -> None:
    global _MEM_USERS
    _MEM_USERS = users
    try:
        USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
        USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
    except OSError:
        pass


def register_user(name: str, email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    clean_name = name.strip()
    if not clean_name or not clean_email or "@" not in clean_email:
        raise ValueError("Please enter a valid full name and email address.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

    users = _load_users()
    if clean_email in users:
        raise ValueError("An account with this email already exists. Please log in.")

    salt, digest = _hash_password(password)
    users[clean_email] = {
        "name": clean_name,
        "email": clean_email,
        "role": "Grower",
        "salt": salt,
        "password_hash": digest,
    }
    _save_users(users)
    return {"name": clean_name, "email": clean_email, "role": "Grower", "token": secrets.token_urlsafe(24)}


def authenticate_user(email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    users = _load_users()
    record = users.get(clean_email)
    if not record:
        raise ValueError("Invalid email or password.")
    _, digest = _hash_password(password, salt=record["salt"])
    if not hmac.compare_digest(digest, record["password_hash"]):
        raise ValueError("Invalid email or password.")
    return {
        "name": record["name"],
        "email": record["email"],
        "role": record.get("role", "Grower"),
        "token": secrets.token_urlsafe(24),
    }
