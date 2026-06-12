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
        index = client.index(INDEX_NAME)
        index.update_searchable_attributes(["titulo", "resumo", "fonte_nome"])
        index.update_filterable_attributes(["fonte_id", "pessoa_id"])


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
    query: str, limit: int = 50, allowed_ids: list[int] | None = None
) -> list[int] | None:
    """Retorna IDs de notícias ou None se Meilisearch indisponível."""
    client = _client()
    if not client or not query.strip():
        return None
    try:
        ensure_index()
        result = client.index(INDEX_NAME).search(query, {"limit": limit})
        ids = [hit["id"] for hit in result.get("hits", [])]
        if allowed_ids is not None:
            allowed = set(allowed_ids)
            ids = [i for i in ids if i in allowed]
        return ids
    except Exception as exc:
        logger.warning("Busca Meilisearch falhou: %s", exc)
        return None
