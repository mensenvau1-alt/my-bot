"""Telegram WebApp initData validation, JWT tokens and password hashing."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from fastapi import HTTPException, status

from app.core.config import settings

# --------------------------------------------------------------------------- #
# Telegram initData validation (https://core.telegram.org/bots/webapps)
# --------------------------------------------------------------------------- #
MAX_INIT_DATA_AGE = 24 * 60 * 60  # 24 hours


def _signing_key(bot_token: str) -> bytes:
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def validate_init_data(init_data: str, bot_token: str | None = None) -> dict:
    """Validate Telegram initData and return its fields. Raises HTTPException on failure."""
    token = bot_token or settings.bot_token
    if not token:
        raise HTTPException(status_code=503, detail="Bot token is not configured on the server")

    try:
        pairs = dict(parse_qsl(init_data, strict_parsing=True, keep_blank_values=True))
    except ValueError as exc:  # pragma: no cover - malformed payload
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Malformed init data") from exc

    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing init data hash")

    check_string = "\n".join(f"{key}={pairs[key]}" for key in sorted(pairs))
    expected = hmac.new(_signing_key(token), check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid init data signature")

    auth_date = int(pairs.get("auth_date", "0") or 0)
    if not auth_date or time.time() - auth_date > MAX_INIT_DATA_AGE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Init data expired")

    user_raw = pairs.get("user")
    if not user_raw:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Init data has no user")
    try:
        user = json.loads(user_raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Init data user is invalid") from exc
    if "id" not in user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Init data user has no id")

    return {
        "user": user,
        "auth_date": auth_date,
        "query_id": pairs.get("query_id"),
        "start_param": pairs.get("start_param"),
        "raw": pairs,
    }


# --------------------------------------------------------------------------- #
# Tokens (HMAC signed, stateless, compact)
# --------------------------------------------------------------------------- #
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def create_token(subject: str, scope: str, ttl_seconds: int = 60 * 60 * 12) -> str:
    payload = {"sub": subject, "scope": scope, "exp": int(time.time()) + ttl_seconds}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(settings.secret_key.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def decode_token(token: str, scope: str | None = None) -> dict:
    try:
        body, sig = token.split(".")
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token") from exc
    expected = _b64(hmac.new(settings.secret_key.encode(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(expected, sig):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token signature")
    try:
        payload = json.loads(_unb64(body))
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token payload") from exc
    if payload.get("exp", 0) < time.time():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token expired")
    if scope and payload.get("scope") != scope:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Wrong token scope")
    return payload


# --------------------------------------------------------------------------- #
# Password hashing (scrypt from the standard library)
# --------------------------------------------------------------------------- #
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(digest.hex(), digest_hex)
