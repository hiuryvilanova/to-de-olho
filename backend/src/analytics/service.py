"""Analytics avançados: comparativo temporal e geo."""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa


async def comparativo_temporal(
    db: AsyncSession, pessoa_id: int
) -> dict:
    agora = datetime.utcnow()
    inicio_mes = agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if inicio_mes.month == 1:
        inicio_mes_anterior = inicio_mes.replace(year=inicio_mes.year - 1, month=12)
    else:
        inicio_mes_anterior = inicio_mes.replace(month=inicio_mes.month - 1)

    async def _periodo_stats(inicio: datetime, fim: datetime) -> dict:
        q = (
            select(Mencao.sentimento, func.count(Mencao.id))
            .join(Noticia, Mencao.noticia_id == Noticia.id)
            .where(Mencao.pessoa_id == pessoa_id)
            .where(Mencao.criado_em >= inicio)
            .where(Mencao.criado_em < fim)
            .group_by(Mencao.sentimento)
        )
        result = await db.execute(q)
        counts = {row[0]: row[1] for row in result.all()}
        total = sum(counts.values())
        neg = counts.get("negativo", 0)
        pos = counts.get("positivo", 0)
        return {
            "total": total,
            "positivas": pos,
            "negativas": neg,
            "neutras": counts.get("neutro", 0),
            "mistas": counts.get("misto", 0),
            "taxa_negativa": round(neg / total * 100, 1) if total else 0,
        }

    mes_atual = await _periodo_stats(inicio_mes, agora + timedelta(days=1))
    mes_anterior = await _periodo_stats(inicio_mes_anterior, inicio_mes)

    variacao = mes_atual["total"] - mes_anterior["total"]
    variacao_neg = mes_atual["negativas"] - mes_anterior["negativas"]

    return {
        "mes_atual": {**mes_atual, "label": inicio_mes.strftime("%Y-%m")},
        "mes_anterior": {**mes_anterior, "label": inicio_mes_anterior.strftime("%Y-%m")},
        "variacao_total": variacao,
        "variacao_negativas": variacao_neg,
        "tendencia": "piora" if variacao_neg > 2 else "melhora" if variacao_neg < -2 else "estavel",
    }


async def mapa_geografico(db: AsyncSession, pessoa_ids: list[int] | None = None) -> list[dict]:
    query = (
        select(Pessoa.estado, func.count(Mencao.id))
        .join(Mencao, Mencao.pessoa_id == Pessoa.id)
        .where(Pessoa.estado.isnot(None))
        .group_by(Pessoa.estado)
        .order_by(func.count(Mencao.id).desc())
    )
    if pessoa_ids is not None:
        if not pessoa_ids:
            return []
        query = query.where(Pessoa.id.in_(pessoa_ids))

    result = await db.execute(query)
    rows = result.all()
    total = sum(r[1] for r in rows) or 1
    return [
        {
            "estado": row[0],
            "mencoes": row[1],
            "percentual": round(row[1] / total * 100, 1),
        }
        for row in rows
    ]


async def mapa_geografico_cidades(
    db: AsyncSession, pessoa_id: int, limit: int = 10
) -> list[dict]:
    result = await db.execute(
        select(Pessoa.cidade, func.count(Mencao.id))
        .join(Mencao, Mencao.pessoa_id == Pessoa.id)
        .where(Pessoa.id == pessoa_id)
        .where(Pessoa.cidade.isnot(None))
        .group_by(Pessoa.cidade)
        .order_by(func.count(Mencao.id).desc())
        .limit(limit)
    )
    return [{"cidade": row[0], "mencoes": row[1]} for row in result.all()]
