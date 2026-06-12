"""Testes CSRF."""

from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from src.core.csrf import CSRF_HEADER, validate_csrf


def _request(method: str, path: str, cookies: dict | None = None, headers: dict | None = None):
    req = MagicMock()
    req.method = method
    req.url.path = path
    req.cookies = cookies or {}
    req.headers = headers or {}
    return req


def test_csrf_skips_get():
    validate_csrf(_request("GET", "/api/pessoas/"))


def test_csrf_skips_login():
    validate_csrf(_request("POST", "/api/auth/login"))


def test_csrf_requires_token_on_cookie_auth():
    with pytest.raises(HTTPException) as exc:
        validate_csrf(
            _request(
                "POST",
                "/api/pessoas/",
                cookies={"tdo_token": "jwt"},
                headers={},
            )
        )
    assert exc.value.status_code == 403


def test_csrf_valid_double_submit():
    validate_csrf(
        _request(
            "POST",
            "/api/pessoas/",
            cookies={"tdo_token": "jwt", "tdo_csrf": "abc"},
            headers={CSRF_HEADER: "abc"},
        )
    )
