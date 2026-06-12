from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.regras.models import RegraAlerta
from src.regras.schemas import RegraAlertaCreate, RegraAlertaUpdate


async def list_regras(db: AsyncSession, usuario_id: int) -> list[RegraAlerta]:
    result = await db.execute(
        select(RegraAlerta)
        .where(RegraAlerta.usuario_id == usuario_id)
        .order_by(RegraAlerta.criado_em.desc())
    )
    return list(result.scalars().all())


async def create_regra(db: AsyncSession, usuario_id: int, data: RegraAlertaCreate) -> RegraAlerta:
    regra = RegraAlerta(usuario_id=usuario_id, **data.model_dump())
    db.add(regra)
    await db.flush()
    await db.refresh(regra)
    return regra


async def update_regra(
    db: AsyncSession, regra: RegraAlerta, data: RegraAlertaUpdate
) -> RegraAlerta:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(regra, key, value)
    await db.flush()
    await db.refresh(regra)
    return regra


async def delete_regra(db: AsyncSession, regra: RegraAlerta) -> None:
    await db.delete(regra)
    await db.flush()
