from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import get_owned_pessoa_ids
from src.core.access import require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user, require_analista
from src.curadoria.service import list_mencoes_pendentes, validar_mencao
from src.mencoes.models import Mencao
from sqlalchemy import select

router = APIRouter(prefix="/api/curadoria", tags=["Curadoria"])


class ValidarRequest(BaseModel):
    validada: bool


@router.get("/pendentes")
async def pendentes(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    pessoa_ids = await get_owned_pessoa_ids(db, user)
    items, total = await list_mencoes_pendentes(db, pessoa_ids, page, per_page)
    return {"items": items, "total": total, "page": page, "per_page": per_page}


@router.put("/mencoes/{mencao_id}/validar")
async def validar(
    mencao_id: int,
    body: ValidarRequest,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    result = await db.execute(select(Mencao).where(Mencao.id == mencao_id))
    mencao = result.scalar_one_or_none()
    if not mencao:
        raise HTTPException(status_code=404, detail="Menção não encontrada")
    await require_pessoa_access(db, mencao.pessoa_id, user, write=True)
    updated = await validar_mencao(db, mencao_id, body.validada, user.id)
    return {"message": "Menção atualizada", "validada": updated.validada if updated else None}
