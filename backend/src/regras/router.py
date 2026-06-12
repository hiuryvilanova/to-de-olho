from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import can_write, require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.regras.models import RegraAlerta
from src.regras.schemas import RegraAlertaCreate, RegraAlertaResponse, RegraAlertaUpdate
from src.regras.service import create_regra, delete_regra, list_regras, update_regra

router = APIRouter(prefix="/api/regras-alerta", tags=["Regras de Alerta"])


@router.get("/", response_model=list[RegraAlertaResponse])
async def listar_regras(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    items = await list_regras(db, user.id)
    return [RegraAlertaResponse.model_validate(r) for r in items]


@router.post("/", response_model=RegraAlertaResponse, status_code=status.HTTP_201_CREATED)
async def criar_regra(
    data: RegraAlertaCreate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    if not can_write(user):
        raise HTTPException(status_code=403, detail="Acesso somente leitura")
    if data.pessoa_id:
        await require_pessoa_access(db, data.pessoa_id, user)
    regra = await create_regra(db, user.id, data)
    return RegraAlertaResponse.model_validate(regra)


@router.put("/{regra_id}", response_model=RegraAlertaResponse)
async def atualizar_regra(
    regra_id: int,
    data: RegraAlertaUpdate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    if not can_write(user):
        raise HTTPException(status_code=403, detail="Acesso somente leitura")
    result = await db.execute(select(RegraAlerta).where(RegraAlerta.id == regra_id))
    regra = result.scalar_one_or_none()
    if not regra or regra.usuario_id != user.id:
        raise HTTPException(status_code=404, detail="Regra não encontrada")
    if data.pessoa_id:
        await require_pessoa_access(db, data.pessoa_id, user)
    updated = await update_regra(db, regra, data)
    return RegraAlertaResponse.model_validate(updated)


@router.delete("/{regra_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_regra(
    regra_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    if not can_write(user):
        raise HTTPException(status_code=403, detail="Acesso somente leitura")
    result = await db.execute(select(RegraAlerta).where(RegraAlerta.id == regra_id))
    regra = result.scalar_one_or_none()
    if not regra or regra.usuario_id != user.id:
        raise HTTPException(status_code=404, detail="Regra não encontrada")
    await delete_regra(db, regra)
