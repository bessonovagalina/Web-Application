"""Salted password hashing and signed, expiring JWT access tokens."""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt

SECRET = os.environ.get("JWT_SECRET", "local-development-only-change-this-key-9db2a9")
ISSUER = "study-planner-task4"
TTL = 3600


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    return salt.hex() + ":" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split(":")
        candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
        return hmac.compare_digest(candidate, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False


def issue_token(user: dict) -> dict:
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": str(user["id"]), "ver": user["token_version"],
                        "iss": ISSUER, "iat": now,
                        "exp": now + timedelta(seconds=TTL)}, SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": TTL}


def decode_token(token: str) -> dict:
    return jwt.decode(token, SECRET, algorithms=["HS256"], issuer=ISSUER,
                      options={"require": ["sub", "ver", "iss", "iat", "exp"]})
