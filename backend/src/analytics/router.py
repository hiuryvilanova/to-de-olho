from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.analytics.service import comparativo_temporal, mapa_geografico, mapa_geografico_cidades
from src.auth.models import Usuario
from src.core.access import get_owned_pessoa_ids, require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/pessoas/{pessoa_id}/comparativo-temporal")
async def get_comparativo_temporal(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    return await comparativo_temporal(db, pessoa_id)


@router.get("/geo/estados")
async def get_geo_estados(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    pessoa_ids = await get_owned_pessoa_ids(db, user)
    return await mapa_geografico(db, pessoa_ids)


@router.get("/pessoas/{pessoa_id}/geo/cidades")
async def get_geo_cidades(
    pessoa_id: int,
    limit: int = Query(10, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    return await mapa_geografico_cidades(db, pessoa_id, limit)
