"""
Coletores de redes sociais via APIs oficiais.

Requer chaves configuradas em .env; faz fallback silencioso quando ausentes.
"""

import logging
from datetime import datetime

from src.coleta.collectors import _get_json_with_retry, collect_from_gnews
from src.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def _get_json_with_headers(url: str, params: dict, headers: dict | None = None) -> dict | None:
    import httpx

    try:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.get(url, params=params, headers=headers or {})
            response.raise_for_status()
            return response.json()
    except Exception as exc:
        logger.warning("Social API request failed %s: %s", url, exc)
        return None


def _article(
    titulo: str,
    url: str,
    fonte_nome: str,
    resumo: str,
    coletado_por: str,
    data_publicacao=None,
) -> dict:
    return {
        "titulo": titulo,
        "url": url,
        "autor": fonte_nome,
        "fonte_nome": fonte_nome,
        "data_publicacao": data_publicacao,
        "conteudo_completo": resumo,
        "resumo": (resumo or titulo)[:500],
        "imagem_url": None,
        "coletado_por": coletado_por,
    }


async def collect_from_youtube(handle: str, nome: str, max_results: int = 10) -> list[dict]:
    if not settings.youtube_api_key:
        return []
    clean = handle.lstrip("@").strip()
    channel_resp = await _get_json_with_retry(
        "https://www.googleapis.com/youtube/v3/search",
        {
            "part": "snippet",
            "q": clean,
            "type": "channel",
            "maxResults": 1,
            "key": settings.youtube_api_key,
        },
    )
    if not channel_resp:
        return []
    items = channel_resp.get("items", [])
    if not items:
        return []
    channel_id = items[0].get("id", {}).get("channelId")
    if not channel_id:
        return []

    search_resp = await _get_json_with_retry(
        "https://www.googleapis.com/youtube/v3/search",
        {
            "part": "snippet",
            "channelId": channel_id,
            "order": "date",
            "maxResults": max_results,
            "type": "video",
            "key": settings.youtube_api_key,
        },
    )
    if not search_resp:
        return []

    articles = []
    for item in search_resp.get("items", []):
        vid = item.get("id", {}).get("videoId")
        snippet = item.get("snippet", {})
        if not vid:
            continue
        published = snippet.get("publishedAt")
        pub_date = None
        if published:
            try:
                pub_date = datetime.fromisoformat(published.replace("Z", "+00:00")).date()
            except ValueError:
                pub_date = None
        articles.append(
            _article(
                titulo=snippet.get("title", f"Vídeo de {clean}"),
                url=f"https://www.youtube.com/watch?v={vid}",
                fonte_nome="YouTube",
                resumo=snippet.get("description", "") or snippet.get("title", ""),
                coletado_por="youtube_api",
                data_publicacao=pub_date,
            )
        )
    return articles


async def collect_from_twitter(handle: str, nome: str, max_results: int = 10) -> list[dict]:
    if not settings.twitter_bearer_token:
        return []
    clean = handle.lstrip("@").strip()
    data = await _get_json_with_headers(
        "https://api.twitter.com/2/tweets/search/recent",
        {
            "query": f"from:{clean} OR @{clean} OR {nome}",
            "max_results": str(min(max_results, 100)),
            "tweet.fields": "created_at,text,author_id",
        },
        headers={"Authorization": f"Bearer {settings.twitter_bearer_token}"},
    )
    if not data:
        return []

    articles = []
    for tweet in data.get("data", []):
        text = tweet.get("text", "")
        tid = tweet.get("id")
        if not tid or not text:
            continue
        articles.append(
            _article(
                titulo=text[:200],
                url=f"https://twitter.com/{clean}/status/{tid}",
                fonte_nome="Twitter/X",
                resumo=text,
                coletado_por="twitter_api",
            )
        )
    return articles


async def collect_from_instagram(handle: str, nome: str, max_results: int = 10) -> list[dict]:
    if not settings.instagram_access_token or not settings.instagram_business_account_id:
        return []
    clean = handle.lstrip("@").strip()

    discovery = await _get_json_with_retry(
        f"https://graph.facebook.com/v19.0/{settings.instagram_business_account_id}",
        {
            "fields": f"business_discovery.username({clean}){{media{{caption,permalink,timestamp,media_type}}}}",
            "access_token": settings.instagram_access_token,
        },
    )
    if not discovery:
        return []

    media_list = (
        discovery.get("business_discovery", {}).get("media", {}).get("data", [])
    )
    articles = []
    for media in media_list[:max_results]:
        url = media.get("permalink")
        caption = media.get("caption") or f"Post de @{clean}"
        if not url:
            continue
        articles.append(
            _article(
                titulo=caption[:200],
                url=url,
                fonte_nome="Instagram",
                resumo=caption,
                coletado_por="instagram_api",
            )
        )
    return articles


async def collect_from_social_handles(
    nome: str,
    twitter_handle: str | None = None,
    instagram_handle: str | None = None,
    youtube_handle: str | None = None,
) -> list[dict]:
    """Coleta via APIs oficiais com fallback GNews."""
    articles: list[dict] = []
    seen_urls: set[str] = set()

    async def _add(items: list[dict]) -> None:
        for item in items:
            url = item.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                articles.append(item)

    if youtube_handle:
        await _add(await collect_from_youtube(youtube_handle, nome))
    if twitter_handle:
        await _add(await collect_from_twitter(twitter_handle, nome))
    if instagram_handle:
        await _add(await collect_from_instagram(instagram_handle, nome))

    if not articles:
        for platform, handle in [
            ("twitter", twitter_handle),
            ("instagram", instagram_handle),
            ("youtube", youtube_handle),
        ]:
            if not handle:
                continue
            clean = handle.lstrip("@").strip()
            if not clean:
                continue
            query = f'"{nome}" @{clean} OR site:{platform}.com {clean}'
            gnews = await collect_from_gnews(query, max_results=8)
            for article in gnews:
                article["coletado_por"] = f"social_{platform}_gnews"
                article["fonte_nome"] = article.get("fonte_nome") or platform.capitalize()
            await _add(gnews)

    return articles
