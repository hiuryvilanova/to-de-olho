"""
Radar Reputacional — Mencoes Router
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import get_owned_pessoa_ids, require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user, require_analista
from src.mencoes.models import Alerta
from src.mencoes.schemas import (
    AlertaListResponse,
    AlertaResponse,
    FonteDistribuicao,
    MencaoListResponse,
    MencaoResponse,
    TemaDistribuicao,
    TimelineResponse,
)
from src.mencoes.service import (
    get_fonte_distribuicao,
    get_tema_distribuicao,
    get_timeline,
    list_alertas,
    list_mencoes_by_pessoa,
    marcar_todos_alertas_lidos,
)

router = APIRouter(prefix="/api", tags=["Menções e Análise"])


@router.get("/pessoas/{pessoa_id}/mencoes", response_model=MencaoListResponse)
async def listar_mencoes(
    pessoa_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    sentimento: str | None = None,
    tema: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    items, total = await list_mencoes_by_pessoa(db, pessoa_id, page, per_page, sentimento, tema)
    return MencaoListResponse(
        items=[MencaoResponse(**item) for item in items],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/pessoas/{pessoa_id}/timeline", response_model=TimelineResponse)
async def timeline_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    items = await get_timeline(db, pessoa_id)
    return TimelineResponse(items=items)


@router.get("/pessoas/{pessoa_id}/temas", response_model=list[TemaDistribuicao])
async def temas_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    return await get_tema_distribuicao(db, pessoa_id)


@router.get("/pessoas/{pessoa_id}/fontes-dist", response_model=list[FonteDistribuicao])
async def fontes_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    return await get_fonte_distribuicao(db, pessoa_id)


@router.get("/alertas", response_model=AlertaListResponse)
async def listar_alertas(
    pessoa_id: int | None = None,
    apenas_nao_lidos: bool = False,
    severidade: str | None = None,
    tipo: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    owned_ids = await get_owned_pessoa_ids(db, user)
    if pessoa_id:
        await require_pessoa_access(db, pessoa_id, user)
    items, total = await list_alertas(
        db,
        pessoa_ids=owned_ids,
        pessoa_id=pessoa_id,
        apenas_nao_lidos=apenas_nao_lidos,
        severidade=severidade,
        tipo=tipo,
        page=page,
        per_page=per_page,
    )
    return AlertaListResponse(
        items=[AlertaResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.put("/alertas/{alerta_id}/lido")
async def marcar_lido(
    alerta_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    result = await db.execute(select(Alerta).where(Alerta.id == alerta_id))
    alerta = result.scalar_one_or_none()
    if not alerta:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    await require_pessoa_access(db, alerta.pessoa_id, user)
    alerta.lido = True
    await db.flush()
    return {"message": "Alerta marcado como lido"}


@router.put("/alertas/marcar-todos-lidos")
async def marcar_todos_lidos(
    pessoa_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    if pessoa_id:
        await require_pessoa_access(db, pessoa_id, user, write=True)
    updated = await marcar_todos_alertas_lidos(db, pessoa_id=pessoa_id)
    return {"message": "Alertas atualizados", "total_atualizados": updated}
