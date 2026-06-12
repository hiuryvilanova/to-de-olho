"""
Radar Reputacional — Global Dependencies

FastAPI dependency injection for auth and database.
"""

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.config import get_settings
from src.core.database import get_db
from src.core.security import decode_access_token

settings = get_settings()
security_scheme = HTTPBearer(auto_error=False)


def _extract_token(
    credentials: HTTPAuthorizationCredentials | None,
    cookie_token: str | None,
) -> str | None:
    if cookie_token:
        return cookie_token
    if credentials:
        return credentials.credentials
    return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    tdo_token: str | None = Cookie(None, alias=settings.auth_cookie_name),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    """Extract and validate the current user from JWT cookie or Bearer token."""
    raw_token = _extract_token(credentials, tdo_token)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não autenticado",
        )

    payload = decode_access_token(raw_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código de acesso inválido ou expirado",
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código de acesso inválido",
        )

    result = await db.execute(select(Usuario).where(Usuario.id == int(user_id)))
    user = result.scalar_one_or_none()

    if user is None or not user.ativo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado ou inativo",
        )

    return user


async def require_admin(user: Usuario = Depends(get_current_user)) -> Usuario:
    """Require the current user to have admin role."""
    if user.papel != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores",
        )
    return user


async def require_analista(user: Usuario = Depends(get_current_user)) -> Usuario:
    """Require write access (admin or analista)."""
    if user.papel not in ("admin", "analista"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a analistas e administradores",
        )
    return user
