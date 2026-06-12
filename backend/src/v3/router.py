"""
Radar Reputacional — V3 Router
"""

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import filter_allowed_pessoa_ids, get_owned_pessoa_ids
from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.v3.service import comparar_pessoas_v3, get_grafo_conexoes, mapa_narrativas_v3

router = APIRouter(prefix="/api/v3", tags=["V3 - Inteligência Avançada"])


class CompararRequest(BaseModel):
    pessoa_ids: list[int] = Field(min_length=2, max_length=8)


@router.get("/grafo")
async def grafo_conexoes(
    pessoa_ids: str | None = Query(None, description="Ex: 1,2,3"),
    limit: int = Query(200, ge=30, le=1000),
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    ids = None
    if pessoa_ids:
        raw = [int(p.strip()) for p in pessoa_ids.split(",") if p.strip().isdigit()]
        ids = await filter_allowed_pessoa_ids(db, user, raw)
    else:
        owned = await get_owned_pessoa_ids(db, user)
        if owned is not None:
            ids = owned
    return await get_grafo_conexoes(db, pessoa_ids=ids, limit=limit)


@router.post("/comparar")
async def comparar_pessoas(
    body: CompararRequest,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    allowed = await filter_allowed_pessoa_ids(db, user, body.pessoa_ids)
    if len(allowed) < 2:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Selecione pessoas às quais você tem acesso",
        )
    return await comparar_pessoas_v3(db, pessoa_ids=allowed)


@router.get("/narrativas")
async def mapa_narrativas(
    pessoa_id: int | None = None,
    limit: int = Query(12, ge=3, le=30),
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    if pessoa_id is not None:
        allowed = await filter_allowed_pessoa_ids(db, user, [pessoa_id])
        if not allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado")
        return await mapa_narrativas_v3(db, pessoa_id=allowed[0], limit=limit)

    owned = await get_owned_pessoa_ids(db, user)
    if owned is not None and not owned:
        return {"items": []}
    return await mapa_narrativas_v3(db, pessoa_id=None, limit=limit, pessoa_ids=owned)
