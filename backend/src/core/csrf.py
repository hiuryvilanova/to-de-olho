"""Proteção CSRF double-submit cookie para autenticação via cookie."""

import secrets

from fastapi import HTTPException, Request, Response, status

from src.core.config import get_settings

settings = get_settings()

CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})
CSRF_EXEMPT_PATHS = frozenset({
    "/api/auth/login",
    "/api/auth/registro",
    "/api/auth/esqueci-senha",
    "/api/auth/redefinir-senha",
    "/api/public/stats",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
})


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response: Response, token: str) -> None:
    cookie_opts = settings.cookie_settings
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        httponly=False,
        secure=cookie_opts["secure"],
        samesite=cookie_opts["samesite"],
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )


def clear_csrf_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.csrf_cookie_name, path="/")


def validate_csrf(request: Request) -> None:
    if request.method in SAFE_METHODS:
        return
    if request.url.path in CSRF_EXEMPT_PATHS:
        return
    if request.url.path.startswith("/api/public"):
        return

    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return

    cookie_token = request.cookies.get(settings.auth_cookie_name)
    if not cookie_token:
        return

    csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
    csrf_header = request.headers.get(CSRF_HEADER)
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token de segurança inválido ou ausente",
        )
