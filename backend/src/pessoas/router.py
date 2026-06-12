"""
Radar Reputacional — Pessoas Router
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.coleta.models import TarefaColeta
from src.coleta.tasks import coletar_noticias_pessoa_task
from src.core.access import can_write, require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user, require_analista
from src.pessoas.schemas import (
    PessoaCreate,
    PessoaListResponse,
    PessoaResumo,
    PessoaResponse,
    PessoaUpdate,
)
from src.pessoas.service import (
    create_pessoa,
    delete_pessoa,
    get_pessoa_resumo,
    list_pessoas,
    list_pessoas_com_resumo,
    update_pessoa,
)

router = APIRouter(prefix="/api/pessoas", tags=["Pessoas"])


@router.post("/", response_model=PessoaResponse, status_code=status.HTTP_201_CREATED)
async def criar_pessoa(
    data: PessoaCreate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    pessoa = await create_pessoa(db, data, user.id, user.organizacao_id)
    return PessoaResponse.model_validate(pessoa)


@router.get("/", response_model=PessoaListResponse)
async def listar_pessoas(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    items, total = await list_pessoas(db, user, page, per_page, search)
    return PessoaListResponse(
        items=[PessoaResponse.model_validate(p) for p in items],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/com-resumo", response_model=list[PessoaResumo])
async def listar_pessoas_com_resumo(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=50),
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return await list_pessoas_com_resumo(db, user, page, per_page, search)


@router.get("/{pessoa_id}", response_model=PessoaResponse)
async def obter_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    pessoa = await require_pessoa_access(db, pessoa_id, user)
    return PessoaResponse.model_validate(pessoa)


@router.put("/{pessoa_id}", response_model=PessoaResponse)
async def atualizar_pessoa(
    pessoa_id: int,
    data: PessoaUpdate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    pessoa = await require_pessoa_access(db, pessoa_id, user, write=True)
    updated = await update_pessoa(db, pessoa, data)
    return PessoaResponse.model_validate(updated)


@router.delete("/{pessoa_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    pessoa = await require_pessoa_access(db, pessoa_id, user, write=True)
    await delete_pessoa(db, pessoa)


@router.get("/{pessoa_id}/resumo", response_model=PessoaResumo)
async def resumo_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    resumo = await get_pessoa_resumo(db, pessoa_id)
    if not resumo:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada")
    return resumo


@router.post("/{pessoa_id}/coletar")
async def coletar_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    await require_pessoa_access(db, pessoa_id, user, write=True)

    tarefa = TarefaColeta(
        pessoa_id=pessoa_id,
        status="pendente",
        tipo="manual",
    )
    db.add(tarefa)
    await db.flush()
    await db.refresh(tarefa)

    celery_task = coletar_noticias_pessoa_task.delay(tarefa.id, pessoa_id)
    return {
        "message": "Coleta enfileirada",
        "tarefa_id": tarefa.id,
        "task_id": celery_task.id,
        "status": "pendente",
    }


@router.get("/{pessoa_id}/dossie")
async def obter_dossie(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    from src.pessoas.intelligence import get_dossie_completo
    return await get_dossie_completo(pessoa_id, db)
