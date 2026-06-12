"""Backfill do índice Meilisearch com notícias existentes."""

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.fontes.models import Fonte
from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa
from src.search.meilisearch_client import bulk_index_noticias

logger = logging.getLogger(__name__)


async def backfill_noticias_index(db: AsyncSession, batch_size: int = 200) -> dict:
    """Reindexa todas as notícias com pessoa_id derivado das menções."""
    offset = 0
    total_indexed = 0

    while True:
        result = await db.execute(
            select(Noticia, Fonte.nome)
            .outerjoin(Fonte, Noticia.fonte_id == Fonte.id)
            .order_by(Noticia.id)
            .offset(offset)
            .limit(batch_size)
        )
        rows = result.all()
        if not rows:
            break

        docs = []
        for noticia, fonte_nome in rows:
            mencao_r = await db.execute(
                select(Mencao)
                .where(Mencao.noticia_id == noticia.id)
                .limit(1)
            )
            mencao = mencao_r.scalar_one_or_none()
            pessoa_id = mencao.pessoa_id if mencao else None
            sentimento = mencao.sentimento if mencao else None
            risco = mencao.risco if mencao else None

            docs.append(
                {
                    "id": noticia.id,
                    "titulo": noticia.titulo,
                    "resumo": noticia.resumo or "",
                    "fonte_nome": fonte_nome or "",
                    "fonte_id": noticia.fonte_id,
                    "pessoa_id": pessoa_id,
                    "conteudo_completo": noticia.conteudo_completo or "",
                    "data_publicacao": noticia.data_publicacao.isoformat() if noticia.data_publicacao else None,
                    "sentimento": sentimento,
                    "risco": risco,
                }
            )

        indexed = bulk_index_noticias(docs)
        total_indexed += indexed
        offset += batch_size
        logger.info("Backfill Meilisearch: %s documentos processados", total_indexed)

    return {"indexed": total_indexed}
