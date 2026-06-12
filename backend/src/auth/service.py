"""
Radar Reputacional — Auth Service
"""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.security import create_access_token, hash_password, verify_password
from src.organizacoes.service import create_default_organizacao


async def create_user(db: AsyncSession, nome: str, email: str, senha: str) -> Usuario:
    """Create a new user account with a default organization."""
    org = await create_default_organizacao(db, nome)
    user = Usuario(
        nome=nome,
        email=email,
        senha_hash=hash_password(senha),
        papel="analista",
        organizacao_id=org.id,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, senha: str) -> Usuario | None:
    """Verify credentials and return user if valid."""
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(senha, user.senha_hash):
        return None

    user.ultimo_acesso = datetime.utcnow()
    await db.flush()
    return user


def generate_token(user: Usuario) -> str:
    """Generate a JWT token for the given user."""
    return create_access_token(
        data={"sub": str(user.id), "email": user.email, "papel": user.papel}
    )


async def get_user_by_email(db: AsyncSession, email: str) -> Usuario | None:
    """Find a user by email address."""
    result = await db.execute(select(Usuario).where(Usuario.email == email))
    return result.scalar_one_or_none()


def update_password(user: Usuario, senha_atual: str, senha_nova: str) -> bool:
    if not verify_password(senha_atual, user.senha_hash):
        return False
    user.senha_hash = hash_password(senha_nova)
    return True
