"""Cookie helpers para JWT httpOnly e CSRF."""

from fastapi import Response

from src.core.config import get_settings
from src.core.csrf import generate_csrf_token, set_csrf_cookie

settings = get_settings()


def set_auth_cookie(response: Response, token: str) -> None:
    cookie_opts = settings.cookie_settings
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        httponly=True,
        secure=cookie_opts["secure"],
        samesite=cookie_opts["samesite"],
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )
    set_csrf_cookie(response, generate_csrf_token())


def clear_auth_cookie(response: Response) -> None:
    from src.core.csrf import clear_csrf_cookie

    response.delete_cookie(key=settings.auth_cookie_name, path="/")
    clear_csrf_cookie(response)
