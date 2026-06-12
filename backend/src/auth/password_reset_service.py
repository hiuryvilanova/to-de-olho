"""Serviço de recuperação de senha."""

import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.email_service import send_password_reset_email
from src.auth.models import Usuario
from src.auth.password_reset_models import PasswordResetToken
from src.core.config import get_settings
from src.core.security import hash_password

settings = get_settings()


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def request_password_reset(db: AsyncSession, email: str) -> str | None:
    """Cria token e envia e-mail. Retorna token bruto em dev (sem SMTP) ou None."""
    result = await db.execute(select(Usuario).where(Usuario.email == email, Usuario.ativo.is_(True)))
    user = result.scalar_one_or_none()
    if not user:
        return None

    raw_token = secrets.token_urlsafe(32)
    token = PasswordResetToken(
        usuario_id=user.id,
        token_hash=_hash_token(raw_token),
        expires_at=datetime.utcnow() + timedelta(minutes=settings.password_reset_expire_minutes),
    )
    db.add(token)
    await db.flush()

    reset_url = f"{settings.frontend_url.rstrip('/')}/redefinir-senha?token={raw_token}"
    send_password_reset_email(user.email, reset_url)

    if not settings.smtp_host:
        return raw_token
    return None


async def reset_password_with_token(db: AsyncSession, raw_token: str, senha_nova: str) -> bool:
    token_hash = _hash_token(raw_token)
    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > datetime.utcnow(),
        )
    )
    reset = result.scalar_one_or_none()
    if not reset:
        return False

    user_result = await db.execute(select(Usuario).where(Usuario.id == reset.usuario_id))
    user = user_result.scalar_one_or_none()
    if not user:
        return False

    user.senha_hash = hash_password(senha_nova)
    reset.used_at = datetime.utcnow()

    await db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.usuario_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=datetime.utcnow())
    )
    await db.flush()
    return True
