"""Middleware ASGI para validação CSRF."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.core.csrf import validate_csrf


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        validate_csrf(request)
        return await call_next(request)
