"""
Radar Reputacional — News Collectors

Fetches news from external APIs (NewsAPI.org, GNews, RSS feeds).
"""

import hashlib
import logging
import asyncio
from datetime import date, datetime
from typing import Any

import httpx
import feedparser

from src.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
REQUEST_TIMEOUT_SECONDS = 25
REQUEST_RETRIES = 2


async def _get_json_with_retry(url: str, params: dict) -> dict | None:
    for attempt in range(REQUEST_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
        except Exception as exc:
            if attempt >= REQUEST_RETRIES:
                logger.error("HTTP request failed after retries for %s: %s", url, exc)
                return None
            await asyncio.sleep(1.5 * (attempt + 1))


async def _get_text_with_retry(url: str) -> str | None:
    for attempt in range(REQUEST_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.text
        except Exception as exc:
            if attempt >= REQUEST_RETRIES:
                logger.warning("HTTP text request failed for %s: %s", url, exc)
                return None
            await asyncio.sleep(1.5 * (attempt + 1))


async def collect_from_newsapi(query: str, page_size: int = 20) -> list[dict]:
    """Collect news articles from NewsAPI.org."""
    if not settings.news_api_key:
        logger.warning("NEWS_API_KEY not configured, skipping NewsAPI collection")
        return []

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "language": "pt",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": settings.news_api_key,
    }

    data = await _get_json_with_retry(url, params)
    if data is None:
        return []
    articles = []
    for article in data.get("articles", []):
        articles.append(_normalize_article(article, "newsapi"))
    return articles


async def collect_from_gnews(query: str, max_results: int = 20) -> list[dict]:
    """Collect news articles from GNews API."""
    if not settings.gnews_api_key:
        logger.warning("GNEWS_API_KEY not configured, skipping GNews collection")
        return []

    url = "https://gnews.io/api/v4/search"
    params = {
        "q": query,
        "lang": "pt",
        "country": "br",
        "max": max_results,
        "token": settings.gnews_api_key,
    }

    data = await _get_json_with_retry(url, params)
    if data is None:
        return []
    articles = []
    for article in data.get("articles", []):
        articles.append({
            "titulo": article.get("title", ""),
            "url": article.get("url", ""),
            "autor": article.get("source", {}).get("name"),
            "fonte_nome": article.get("source", {}).get("name", ""),
            "data_publicacao": _parse_date(article.get("publishedAt")),
            "conteudo_completo": article.get("content", ""),
            "resumo": article.get("description", ""),
            "imagem_url": article.get("image"),
            "coletado_por": "gnews",
        })
    return articles


# Pre-configured RSS feeds for Brazilian news portals
RSS_FEEDS = {
    "G1": "https://g1.globo.com/rss/g1/",
    "Folha de S.Paulo": "https://feeds.folha.uol.com.br/poder/rss091.xml",
    "Agência Brasil": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml",
    "Estadão": "https://www.estadao.com.br/feed/",
    "Poder360": "https://www.poder360.com.br/feed/",
}


async def collect_from_rss(query: str) -> list[dict]:
    """Collect news from RSS feeds and filter by query terms."""
    query_terms = [t.lower().strip() for t in query.split() if len(t) > 2]
    all_articles = []

    for fonte_nome, feed_url in RSS_FEEDS.items():
        content = await _get_text_with_retry(feed_url)
        if not content:
            continue
        try:
            feed = feedparser.parse(content)
            for entry in feed.entries[:50]:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                combined = f"{title} {summary}".lower()

                # Check if any query term matches
                if any(term in combined for term in query_terms):
                    all_articles.append({
                        "titulo": title,
                        "url": entry.get("link", ""),
                        "autor": entry.get("author"),
                        "fonte_nome": fonte_nome,
                        "data_publicacao": _parse_feed_date(entry),
                        "conteudo_completo": summary,
                        "resumo": summary[:500] if summary else "",
                        "imagem_url": _extract_image(entry),
                        "coletado_por": "rss",
                    })
        except Exception as exc:
            logger.warning("RSS parse error for %s: %s", fonte_nome, exc)
            continue

    return all_articles


def _normalize_article(article: dict, source: str) -> dict:
    """Normalize a NewsAPI article to our standard format."""
    return {
        "titulo": article.get("title", ""),
        "url": article.get("url", ""),
        "autor": article.get("author"),
        "fonte_nome": article.get("source", {}).get("name", ""),
        "data_publicacao": _parse_date(article.get("publishedAt")),
        "conteudo_completo": article.get("content", ""),
        "resumo": article.get("description", ""),
        "imagem_url": article.get("urlToImage"),
        "coletado_por": source,
    }


def _parse_date(date_str: str | None) -> date | None:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
    except (ValueError, AttributeError):
        return None


def _parse_feed_date(entry: Any) -> date | None:
    published = entry.get("published_parsed") or entry.get("updated_parsed")
    if published:
        try:
            from time import mktime
            return datetime.fromtimestamp(mktime(published)).date()
        except Exception:
            return None
    return None


def _extract_image(entry: Any) -> str | None:
    # Try media_content first
    media = entry.get("media_content", [])
    if media and isinstance(media, list):
        return media[0].get("url")
    # Try enclosures
    enclosures = entry.get("enclosures", [])
    if enclosures:
        return enclosures[0].get("href")
    return None


def compute_content_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


DOU_SEARCH_URL = "https://www.in.gov.br/consulta/-/buscar/dou"


def _parse_dou_items(items: list) -> list[dict]:
    articles = []
    for item in items:
        title = item.get("title") or item.get("titulo") or item.get("titlePlain") or ""
        url = item.get("url") or item.get("urlTitle") or item.get("href") or ""
        if not title:
            continue
        if not url:
            continue
        if not url.startswith("http"):
            url = f"https://www.in.gov.br{url}" if url.startswith("/") else f"https://www.in.gov.br/{url}"
        articles.append({
            "titulo": title,
            "url": url,
            "autor": "Diário Oficial da União",
            "fonte_nome": "DOU",
            "data_publicacao": _parse_date(item.get("pubDate") or item.get("date") or item.get("pubname")),
            "conteudo_completo": item.get("content") or item.get("abstract") or item.get("title") or title,
            "resumo": (item.get("abstract") or item.get("title") or title)[:500],
            "imagem_url": None,
            "coletado_por": "dou",
        })
    return articles


async def _collect_from_dou_html(query: str, max_results: int) -> list[dict]:
    from bs4 import BeautifulSoup

    html = await _get_text_with_retry(f"{DOU_SEARCH_URL}?q={query.replace(' ', '+')}")
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    articles: list[dict] = []
    for link in soup.select("a[href*='/web/dou/'], a[href*='in.gov.br']")[: max_results * 2]:
        title = link.get_text(strip=True)
        href = link.get("href", "")
        if not title or len(title) < 10:
            continue
        if not href.startswith("http"):
            href = f"https://www.in.gov.br{href}" if href.startswith("/") else f"https://www.in.gov.br/{href}"
        articles.append({
            "titulo": title,
            "url": href,
            "autor": "Diário Oficial da União",
            "fonte_nome": "DOU",
            "data_publicacao": None,
            "conteudo_completo": title,
            "resumo": title[:500],
            "imagem_url": None,
            "coletado_por": "dou",
        })
        if len(articles) >= max_results:
            break
    return articles


async def collect_from_dou(query: str, max_results: int = 15) -> list[dict]:
    """Coleta publicações do Diário Oficial da União via busca pública."""
    params = {
        "q": query,
        "s": "todos",
        "exactDate": "all",
        "sortType": "0",
        "delta": str(max_results),
        "currentPage": "1",
    }
    data = await _get_json_with_retry(DOU_SEARCH_URL, params)
    if data:
        items = data.get("jsonArray") or data.get("items") or data.get("hits") or []
        parsed = _parse_dou_items(items[:max_results])
        if parsed:
            return parsed

    return await _collect_from_dou_html(query, max_results)

