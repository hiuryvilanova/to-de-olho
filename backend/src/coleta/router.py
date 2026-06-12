"""
Radar Reputacional — Collection Router

Endpoint to trigger manual data collection for a person.
"""

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.coleta.models import TarefaColeta
from src.coleta.tasks import _run_coleta_job, coletar_noticias_pessoa_task
from src.core.access import require_pessoa_access
from src.core.config import get_settings
from src.core.database import AsyncSessionLocal, get_db
from src.core.dependencies import get_current_user, require_analista

router = APIRouter(prefix="/api/coleta", tags=["Coleta de Dados"])
settings = get_settings()


@router.post("/pessoa/{pessoa_id}")
async def coletar_dados_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_analista),
):
    """Trigger manual news collection for a specific person (async task)."""
    await require_pessoa_access(db, pessoa_id, user, write=True)

    tarefa_id: int
    if settings.environment == "development":
        async with AsyncSessionLocal() as session:
            tarefa = TarefaColeta(pessoa_id=pessoa_id, status="pendente", tipo="manual")
            session.add(tarefa)
            await session.commit()
            await session.refresh(tarefa)
            tarefa_id = tarefa.id
        stats = await _run_coleta_job(tarefa_id, pessoa_id)
        async with AsyncSessionLocal() as session:
            refreshed = await session.execute(select(TarefaColeta).where(TarefaColeta.id == tarefa_id))
            tarefa = refreshed.scalar_one()
        return {
            "message": "Coleta concluída" if "error" not in stats else "Coleta com falha",
            "tarefa_id": tarefa_id,
            "status": tarefa.status,
            "noticias_encontradas": tarefa.noticias_encontradas,
            "noticias_novas": tarefa.noticias_novas,
            "resultado": stats,
        }

    tarefa = TarefaColeta(
        pessoa_id=pessoa_id,
        status="pendente",
        tipo="manual",
    )
    db.add(tarefa)
    await db.flush()
    await db.refresh(tarefa)
    tarefa_id = tarefa.id

    celery_task = coletar_noticias_pessoa_task.delay(tarefa_id, pessoa_id)

    return {
        "message": "Coleta enfileirada",
        "tarefa_id": tarefa_id,
        "task_id": celery_task.id,
        "status": "pendente",
    }


@router.get("/tasks/{task_id}")
async def obter_status_task(
    task_id: str,
    user: Usuario = Depends(get_current_user),
):
    """Get Celery task status by task id."""
    result = AsyncResult(task_id)
    payload = {
        "task_id": task_id,
        "status": result.status,
        "ready": result.ready(),
    }
    if result.successful():
        payload["result"] = result.result
    elif result.failed():
        payload["error"] = str(result.result)
    return payload


@router.get("/tarefas/{tarefa_id}")
async def obter_status_tarefa(
    tarefa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Get collection status from database task registry."""
    result = await db.execute(select(TarefaColeta).where(TarefaColeta.id == tarefa_id))
    tarefa = result.scalar_one_or_none()
    if tarefa is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarefa de coleta não encontrada",
        )
    if tarefa.pessoa_id:
        await require_pessoa_access(db, tarefa.pessoa_id, user)
    return {
        "id": tarefa.id,
        "pessoa_id": tarefa.pessoa_id,
        "status": tarefa.status,
        "tipo": tarefa.tipo,
        "noticias_encontradas": tarefa.noticias_encontradas,
        "noticias_novas": tarefa.noticias_novas,
        "erro": tarefa.erro,
        "iniciado_em": tarefa.iniciado_em,
        "concluido_em": tarefa.concluido_em,
        "criado_em": tarefa.criado_em,
    }
