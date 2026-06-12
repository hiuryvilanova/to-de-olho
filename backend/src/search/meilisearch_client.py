"""
Cliente Meilisearch para busca full-text de notícias.
"""

import logging

import meilisearch

from src.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

INDEX_NAME = "noticias"


def _client() -> meilisearch.Client | None:
    try:
        return meilisearch.Client(settings.meilisearch_url, settings.meilisearch_key)
    except Exception as exc:
        logger.warning("Meilisearch indisponível: %s", exc)
        return None


def ensure_index() -> None:
    client = _client()
    if not client:
        return
    try:
        client.get_index(INDEX_NAME)
    except Exception:
        client.create_index(INDEX_NAME, {"primaryKey": "id"})
    
    try:
        index = client.index(INDEX_NAME)
        index.update_searchable_attributes(["titulo", "resumo", "fonte_nome", "conteudo_completo"])
        index.update_filterable_attributes(["fonte_id", "pessoa_id", "sentimento", "risco"])
        index.update_sortable_attributes(["data_publicacao"])
        index.update_synonyms({
            "bc": ["banco central", "copom"],
            "banco central": ["bc"],
            "cgu": ["controladoria geral da uniao", "controladoria geral da união"],
            "tse": ["tribunal superior eleitoral"],
            "stf": ["supremo tribunal federal", "supremo"],
            "rn": ["rio grande do norte"],
            "rio grande do norte": ["rn"],
            "sp": ["sao paulo", "são paulo"],
            "df": ["distrito federal", "brasilia", "brasília"]
        })
    except Exception as exc:
        logger.warning("Erro ao configurar index Meilisearch: %s", exc)


def bulk_index_noticias(docs: list[dict]) -> int:
    client = _client()
    if not client or not docs:
        return 0
    try:
        ensure_index()
        client.index(INDEX_NAME).add_documents(docs)
        return len(docs)
    except Exception as exc:
        logger.warning("Bulk index Meilisearch falhou: %s", exc)
        return 0


def index_noticia(doc: dict) -> None:
    client = _client()
    if not client:
        return
    try:
        ensure_index()
        client.index(INDEX_NAME).add_documents([doc])
    except Exception as exc:
        logger.warning("Falha ao indexar notícia %s: %s", doc.get("id"), exc)


def search_noticias(
    query: str,
    limit: int = 50,
    allowed_ids: list[int] | None = None,
    sentimento: str | None = None,
    risco: str | None = None,
    sort_by: str | None = "data_publicacao:desc",
) -> list[int] | None:
    """Retorna IDs de notícias ou None se Meilisearch indisponível, suportando filtros e ordenação."""
    client = _client()
    if not client or not query.strip():
        return None
    try:
        ensure_index()
        search_params = {"limit": limit}

        # Filtros no Meilisearch
        filters = []
        if sentimento:
            filters.append(f"sentimento = '{sentimento}'")
        if risco:
            filters.append(f"risco = '{risco}'")
        if filters:
            search_params["filter"] = " AND ".join(filters)

        # Ordenação no Meilisearch
        if sort_by:
            search_params["sort"] = [sort_by]

        result = client.index(INDEX_NAME).search(query, search_params)
        ids = [hit["id"] for hit in result.get("hits", [])]
        if allowed_ids is not None:
            allowed = set(allowed_ids)
            ids = [i for i in ids if i in allowed]
        return ids
    except Exception as exc:
        logger.warning("Busca Meilisearch falhou: %s", exc)
        return None
