"""Telegram initData validation and token tests."""
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest
from fastapi import HTTPException

from app.core.security import create_token, decode_token, hash_password, validate_init_data, verify_password

BOT_TOKEN = "123456:TEST-TOKEN"


def make_init_data(user: dict, auth_date: int | None = None, token: str = BOT_TOKEN) -> str:
    fields = {
        "auth_date": str(auth_date or int(time.time())),
        "query_id": "AAHtest",
        "user": json.dumps(user, separators=(",", ":")),
    }
    check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_valid_init_data():
    data = validate_init_data(make_init_data({"id": 42, "first_name": "Neo"}), BOT_TOKEN)
    assert data["user"]["id"] == 42


def test_tampered_init_data():
    raw = make_init_data({"id": 42})
    tampered = raw.replace("id%22%3A42", "id%22%3A43")  # changes the user id, keeps the original hash
    assert tampered != raw
    with pytest.raises(HTTPException):
        validate_init_data(tampered, BOT_TOKEN)


def test_wrong_bot_token():
    with pytest.raises(HTTPException):
        validate_init_data(make_init_data({"id": 1}), "999:OTHER")


def test_expired_init_data():
    old = int(time.time()) - 60 * 60 * 48
    with pytest.raises(HTTPException):
        validate_init_data(make_init_data({"id": 1}, auth_date=old), BOT_TOKEN)


def test_missing_hash():
    with pytest.raises(HTTPException):
        validate_init_data("auth_date=1&user=%7B%22id%22%3A1%7D", BOT_TOKEN)


def test_tokens_roundtrip():
    token = create_token("42", "user")
    payload = decode_token(token, "user")
    assert payload["sub"] == "42"
    with pytest.raises(HTTPException):
        decode_token(token, "admin")
    with pytest.raises(HTTPException):
        decode_token(token + "x", "user")


def test_expired_token():
    token = create_token("42", "user", ttl_seconds=-1)
    with pytest.raises(HTTPException):
        decode_token(token, "user")


def test_password_hash():
    stored = hash_password("secret-password")
    assert stored != "secret-password"
    assert verify_password("secret-password", stored)
    assert not verify_password("wrong", stored)
