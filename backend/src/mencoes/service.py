"""
Radar Reputacional — Mencoes Service
"""

from sqlalchemy import extract, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.fontes.models import Fonte
from src.mencoes.models import Alerta, Mencao
from src.mencoes.schemas import (
    FonteDistribuicao,
    TemaDistribuicao,
    TimelineItem,
)
from src.noticias.models import Noticia


async def list_mencoes_by_pessoa(
    db: AsyncSession,
    pessoa_id: int,
    page: int = 1,
    per_page: int = 20,
    sentimento: str | None = None,
    tema: str | None = None,
) -> tuple[list[dict], int]:
    """List mentions for a person with flattened news and source info."""
    query = (
        select(
            Mencao,
            Noticia.titulo.label("noticia_titulo"),
            Noticia.url.label("noticia_url"),
            Noticia.data_publicacao.label("noticia_data"),
            Fonte.nome.label("fonte_nome"),
            Fonte.confiabilidade.label("fonte_confiabilidade"),
        )
        .join(Noticia, Mencao.noticia_id == Noticia.id)
        .outerjoin(Fonte, Noticia.fonte_id == Fonte.id)
        .where(Mencao.pessoa_id == pessoa_id)
    )
    count_query = select(func.count()).select_from(Mencao).where(Mencao.pessoa_id == pessoa_id)

    if sentimento:
        query = query.where(Mencao.sentimento == sentimento)
        count_query = count_query.where(Mencao.sentimento == sentimento)
    if tema:
        query = query.where(Mencao.tema_principal == tema)
        count_query = count_query.where(Mencao.tema_principal == tema)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Noticia.data_publicacao.desc().nullslast())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    rows = result.all()

    items = []
    for row in rows:
        mencao = row[0]
        item = {
            "id": mencao.id,
            "pessoa_id": mencao.pessoa_id,
            "noticia_id": mencao.noticia_id,
            "sentimento": mencao.sentimento,
            "sentimento_score": float(mencao.sentimento_score) if mencao.sentimento_score else None,
            "tema_principal": mencao.tema_principal,
            "temas_secundarios": mencao.temas_secundarios or [],
            "risco": mencao.risco,
            "confianca_identificacao": mencao.confianca_identificacao,
            "trecho_relevante": mencao.trecho_relevante,
            "palavras_criticas": mencao.palavras_criticas or [],
            "criado_em": mencao.criado_em,
            "noticia_titulo": row[1],
            "noticia_url": row[2],
            "noticia_data": str(row[3]) if row[3] else None,
            "fonte_nome": row[4],
            "fonte_confiabilidade": row[5],
        }
        items.append(item)

    return items, total


async def get_timeline(db: AsyncSession, pessoa_id: int) -> list[TimelineItem]:
    """Get monthly sentiment breakdown for timeline chart."""
    result = await db.execute(
        select(
            func.to_char(Noticia.data_publicacao, "YYYY-MM").label("mes"),
            Mencao.sentimento,
            func.count(Mencao.id).label("cnt"),
        )
        .join(Noticia, Mencao.noticia_id == Noticia.id)
        .where(Mencao.pessoa_id == pessoa_id)
        .where(Noticia.data_publicacao.isnot(None))
        .group_by("mes", Mencao.sentimento)
        .order_by("mes")
    )
    rows = result.all()

    # Aggregate by month
    months: dict[str, dict] = {}
    for mes, sentimento, cnt in rows:
        if mes not in months:
            months[mes] = {"mes": mes, "positivas": 0, "negativas": 0, "neutras": 0, "mistas": 0, "total": 0}
        if sentimento == "positivo":
            months[mes]["positivas"] = cnt
        elif sentimento == "negativo":
            months[mes]["negativas"] = cnt
        elif sentimento == "neutro":
            months[mes]["neutras"] = cnt
        elif sentimento == "misto":
            months[mes]["mistas"] = cnt
        months[mes]["total"] += cnt

    return [TimelineItem(**data) for data in months.values()]


async def get_tema_distribuicao(db: AsyncSession, pessoa_id: int) -> list[TemaDistribuicao]:
    """Get theme distribution for a person."""
    result = await db.execute(
        select(Mencao.tema_principal, func.count(Mencao.id).label("cnt"))
        .where(Mencao.pessoa_id == pessoa_id)
        .where(Mencao.tema_principal.isnot(None))
        .group_by(Mencao.tema_principal)
        .order_by(func.count(Mencao.id).desc())
    )
    rows = result.all()
    total = sum(r[1] for r in rows) or 1

    return [
        TemaDistribuicao(
            tema=row[0],
            count=row[1],
            percentual=round(row[1] / total * 100, 1),
        )
        for row in rows
    ]


async def get_fonte_distribuicao(db: AsyncSession, pessoa_id: int) -> list[FonteDistribuicao]:
    """Get source distribution for a person."""
    result = await db.execute(
        select(
            Fonte.nome,
            Fonte.confiabilidade,
            func.count(Mencao.id).label("cnt"),
        )
        .join(Noticia, Mencao.noticia_id == Noticia.id)
        .join(Fonte, Noticia.fonte_id == Fonte.id)
        .where(Mencao.pessoa_id == pessoa_id)
        .group_by(Fonte.nome, Fonte.confiabilidade)
        .order_by(func.count(Mencao.id).desc())
    )
    rows = result.all()

    return [
        FonteDistribuicao(fonte=row[0], confiabilidade=row[1], count=row[2])
        for row in rows
    ]


async def list_alertas(
    db: AsyncSession,
    pessoa_ids: list[int] | None = None,
    pessoa_id: int | None = None,
    apenas_nao_lidos: bool = False,
    severidade: str | None = None,
    tipo: str | None = None,
    page: int = 1,
    per_page: int = 50,
) -> tuple[list[Alerta], int]:
    """List alerts with optional scoping and pagination."""
    query = select(Alerta)
    count_query = select(func.count()).select_from(Alerta)

    if pessoa_id:
        query = query.where(Alerta.pessoa_id == pessoa_id)
        count_query = count_query.where(Alerta.pessoa_id == pessoa_id)
    elif pessoa_ids is not None:
        if not pessoa_ids:
            return [], 0
        query = query.where(Alerta.pessoa_id.in_(pessoa_ids))
        count_query = count_query.where(Alerta.pessoa_id.in_(pessoa_ids))

    if apenas_nao_lidos:
        query = query.where(Alerta.lido.is_(False))
        count_query = count_query.where(Alerta.lido.is_(False))
    if severidade:
        if severidade == "alto":
            query = query.where(Alerta.severidade.in_(["alto", "critico"]))
            count_query = count_query.where(Alerta.severidade.in_(["alto", "critico"]))
        else:
            query = query.where(Alerta.severidade == severidade)
            count_query = count_query.where(Alerta.severidade == severidade)
    if tipo:
        query = query.where(Alerta.tipo == tipo)
        count_query = count_query.where(Alerta.tipo == tipo)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Alerta.criado_em.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    items = list(result.scalars().all())

    return items, total


async def create_alerta(db: AsyncSession, **kwargs) -> Alerta:
    alerta = Alerta(**kwargs)
    db.add(alerta)
    await db.flush()
    return alerta


async def marcar_todos_alertas_lidos(db: AsyncSession, pessoa_id: int | None = None) -> int:
    query = update(Alerta).where(Alerta.lido.is_(False)).values(lido=True)
    if pessoa_id is not None:
        query = query.where(Alerta.pessoa_id == pessoa_id)
    result = await db.execute(query)
    await db.flush()
    return int(result.rowcount or 0)
