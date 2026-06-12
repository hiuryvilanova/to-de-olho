"""
Radar Reputacional — Noticias Service
"""

import hashlib

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.noticias.models import Noticia
from src.fontes.models import Fonte


async def create_noticia(db: AsyncSession, **kwargs) -> Noticia:
    """Create a news article, computing content hash for deduplication."""
    content = kwargs.get("conteudo_completo") or kwargs.get("titulo", "")
    kwargs["hash_conteudo"] = hashlib.sha256(content.encode()).hexdigest()

    noticia = Noticia(**kwargs)
    db.add(noticia)
    await db.flush()
    await db.refresh(noticia)
    return noticia


async def get_noticia_by_url(db: AsyncSession, url: str) -> Noticia | None:
    result = await db.execute(select(Noticia).where(Noticia.url == url))
    return result.scalar_one_or_none()


async def list_noticias(
    db: AsyncSession,
    page: int = 1,
    per_page: int = 20,
    fonte_id: int | None = None,
    sentimento: str | None = None,
    risco: str | None = None,
    search: str | None = None,
    sort_by: str | None = "data_publicacao:desc",
    noticia_ids: list[int] | None = None,
) -> tuple[list[dict], int]:
    """List news with flattened source info, supporting sentiment, risk and ordering."""
    query = (
        select(Noticia, Fonte.nome.label("fonte_nome"), Fonte.confiabilidade.label("fonte_confiabilidade"))
        .outerjoin(Fonte, Noticia.fonte_id == Fonte.id)
    )
    count_query = select(func.count()).select_from(Noticia)

    if noticia_ids is not None and not noticia_ids:
        return [], 0

    if search:
        from src.search.meilisearch_client import search_noticias

        meili_ids = search_noticias(
            search,
            limit=200,
            allowed_ids=noticia_ids,
            sentimento=sentimento,
            risco=risco,
            sort_by=sort_by,
        )
        if meili_ids is not None:
            if not meili_ids:
                return [], 0
            query = query.where(Noticia.id.in_(meili_ids))
            count_query = count_query.where(Noticia.id.in_(meili_ids))
        else:
            filter_clause = Noticia.titulo.ilike(f"%{search}%")
            query = query.where(filter_clause)
            count_query = count_query.where(filter_clause)
    else:
        if noticia_ids is not None:
            query = query.where(Noticia.id.in_(noticia_ids))
            count_query = count_query.where(Noticia.id.in_(noticia_ids))

        if sentimento or risco:
            from src.mencoes.models import Mencao
            query = query.join(Mencao, Mencao.noticia_id == Noticia.id)
            count_query = count_query.join(Mencao, Mencao.noticia_id == Noticia.id)
            if sentimento:
                query = query.where(Mencao.sentimento == sentimento)
                count_query = count_query.where(Mencao.sentimento == sentimento)
            if risco:
                query = query.where(Mencao.risco == risco)
                count_query = count_query.where(Mencao.risco == risco)

    if fonte_id:
        query = query.where(Noticia.fonte_id == fonte_id)
        count_query = count_query.where(Noticia.fonte_id == fonte_id)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Ordenação
    if sort_by == "data_publicacao:asc":
        query = query.order_by(Noticia.data_publicacao.asc().nullslast())
    else:
        query = query.order_by(Noticia.data_publicacao.desc().nullslast())

    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    rows = result.all()

    items = []
    for row in rows:
        noticia = row[0]
        mencao = noticia.mencoes[0] if noticia.mencoes else None
        item = {
            "id": noticia.id,
            "titulo": noticia.titulo,
            "url": noticia.url,
            "fonte_id": noticia.fonte_id,
            "fonte_nome": row[1],
            "fonte_confiabilidade": row[2],
            "autor": noticia.autor,
            "data_publicacao": noticia.data_publicacao,
            "resumo": noticia.resumo,
            "imagem_url": noticia.imagem_url,
            "palavras_chave": noticia.palavras_chave or [],
            "coletado_em": noticia.coletado_em,
            "coletado_por": noticia.coletado_por,
            "sentimento": mencao.sentimento if mencao else None,
            "risco": mencao.risco if mencao else None,
            "tema_principal": mencao.tema_principal if mencao else None,
            "trecho_relevante": mencao.trecho_relevante if mencao else None,
        }
        items.append(item)

    return items, total
