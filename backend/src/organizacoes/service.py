import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.organizacoes.models import Organizacao
from src.organizacoes.schemas import OrganizacaoCreate


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:80] or "org"


async def get_organizacao_by_slug(db: AsyncSession, slug: str) -> Organizacao | None:
    result = await db.execute(select(Organizacao).where(Organizacao.slug == slug))
    return result.scalar_one_or_none()


async def create_organizacao(db: AsyncSession, data: OrganizacaoCreate) -> Organizacao:
    org = Organizacao(**data.model_dump())
    db.add(org)
    await db.flush()
    await db.refresh(org)
    return org


async def create_default_organizacao(db: AsyncSession, nome_usuario: str) -> Organizacao:
    base = slugify(nome_usuario)
    slug = base
    counter = 1
    while await get_organizacao_by_slug(db, slug):
        slug = f"{base}-{counter}"
        counter += 1
    return await create_organizacao(
        db,
        OrganizacaoCreate(nome=f"Organização de {nome_usuario}", slug=slug),
    )


async def list_organizacoes(db: AsyncSession) -> list[Organizacao]:
    result = await db.execute(select(Organizacao).where(Organizacao.ativa.is_(True)))
    return list(result.scalars().all())


async def get_organizacao(db: AsyncSession, org_id: int) -> Organizacao | None:
    result = await db.execute(select(Organizacao).where(Organizacao.id == org_id))
    return result.scalar_one_or_none()
