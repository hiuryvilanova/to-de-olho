"""
Controle de acesso — isolamento por usuário, organização e papéis.
"""

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from src.auth.models import Usuario
from src.mencoes.models import Mencao
from src.pessoas.models import Pessoa


def is_admin(user: Usuario) -> bool:
    return user.papel == "admin"


def can_write(user: Usuario) -> bool:
    return user.papel in ("admin", "analista")


def is_global_admin(user: Usuario) -> bool:
    return is_admin(user) and not user.organizacao_id


def pessoa_scope_clause(user: Usuario):
    """SQLAlchemy filter for Pessoa queries."""
    if is_global_admin(user):
        return None
    if user.organizacao_id:
        if is_admin(user):
            return or_(
                Pessoa.organizacao_id == user.organizacao_id,
                Pessoa.organizacao_id.is_(None)
            )
        return or_(
            Pessoa.criado_por == user.id,
            Pessoa.organizacao_id == user.organizacao_id,
            Pessoa.organizacao_id.is_(None)
        )
    if not is_admin(user):
        return or_(
            Pessoa.criado_por == user.id,
            Pessoa.organizacao_id.is_(None)
        )
    return None


def apply_pessoa_scope(query: Select, user: Usuario) -> Select:
    clause = pessoa_scope_clause(user)
    if clause is not None:
        query = query.where(clause)
    return query


async def get_owned_pessoa_ids(db: AsyncSession, user: Usuario) -> list[int] | None:
    if is_global_admin(user):
        return None

    query = select(Pessoa.id)
    query = apply_pessoa_scope(query, user)
    result = await db.execute(query)
    return [row[0] for row in result.all()]


async def filter_allowed_pessoa_ids(
    db: AsyncSession, user: Usuario, pessoa_ids: list[int]
) -> list[int]:
    owned = await get_owned_pessoa_ids(db, user)
    if owned is None:
        return pessoa_ids
    allowed = set(owned)
    return [pid for pid in pessoa_ids if pid in allowed]


async def require_pessoa_access(
    db: AsyncSession, pessoa_id: int, user: Usuario, write: bool = False
) -> Pessoa:
    result = await db.execute(select(Pessoa).where(Pessoa.id == pessoa_id))
    pessoa = result.scalar_one_or_none()
    if not pessoa:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pessoa não encontrada")

    owned = await get_owned_pessoa_ids(db, user)
    if owned is not None and pessoa_id not in owned:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado")

    if write and not can_write(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seu perfil possui acesso somente leitura",
        )
    return pessoa


async def get_accessible_noticia_ids(db: AsyncSession, user: Usuario) -> list[int] | None:
    pessoa_ids = await get_owned_pessoa_ids(db, user)
    if pessoa_ids is None:
        return None
    if not pessoa_ids:
        return []
    result = await db.execute(
        select(Mencao.noticia_id).where(Mencao.pessoa_id.in_(pessoa_ids)).distinct()
    )
    return [row[0] for row in result.all()]
