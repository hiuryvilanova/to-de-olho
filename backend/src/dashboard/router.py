"""
Radar Reputacional — Dashboard Router
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.coleta.models import TarefaColeta
from src.core.access import get_owned_pessoa_ids, is_admin
from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.mencoes.models import Alerta, Mencao
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/resumo")
async def resumo_dashboard(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    pessoa_ids = await get_owned_pessoa_ids(db, user)

    if pessoa_ids is None:
        pessoas_total = (await db.execute(select(func.count(Pessoa.id)))).scalar() or 0
        noticias_total = (await db.execute(select(func.count(Noticia.id)))).scalar() or 0
        mencoes_total = (await db.execute(select(func.count(Mencao.id)))).scalar() or 0
        alertas_ativos = (
            await db.execute(select(func.count(Alerta.id)).where(Alerta.lido.is_(False)))
        ).scalar() or 0
        tarefas_query = select(TarefaColeta).order_by(TarefaColeta.criado_em.desc()).limit(10)
    else:
        pessoas_total = len(pessoa_ids)
        if pessoa_ids:
            noticias_total = (
                await db.execute(
                    select(func.count(Noticia.id.distinct()))
                    .join(Mencao, Mencao.noticia_id == Noticia.id)
                    .where(Mencao.pessoa_id.in_(pessoa_ids))
                )
            ).scalar() or 0
            mencoes_total = (
                await db.execute(
                    select(func.count(Mencao.id)).where(Mencao.pessoa_id.in_(pessoa_ids))
                )
            ).scalar() or 0
            alertas_ativos = (
                await db.execute(
                    select(func.count(Alerta.id)).where(
                        Alerta.pessoa_id.in_(pessoa_ids),
                        Alerta.lido.is_(False),
                    )
                )
            ).scalar() or 0
            tarefas_query = (
                select(TarefaColeta)
                .where(TarefaColeta.pessoa_id.in_(pessoa_ids))
                .order_by(TarefaColeta.criado_em.desc())
                .limit(10)
            )
        else:
            noticias_total = mencoes_total = alertas_ativos = 0
            tarefas_query = select(TarefaColeta).where(TarefaColeta.id == -1)

    tarefas_result = await db.execute(tarefas_query)
    tarefas = tarefas_result.scalars().all()

    return {
        "pessoas_total": pessoas_total,
        "noticias_total": noticias_total,
        "mencoes_total": mencoes_total,
        "alertas_ativos": alertas_ativos,
        "tarefas_recentes": [
            {
                "id": t.id,
                "pessoa_id": t.pessoa_id,
                "status": t.status,
                "tipo": t.tipo,
                "noticias_encontradas": t.noticias_encontradas,
                "noticias_novas": t.noticias_novas,
                "erro": t.erro,
                "criado_em": t.criado_em,
                "concluido_em": t.concluido_em,
            }
            for t in tarefas
        ],
        "is_admin": is_admin(user),
    }
