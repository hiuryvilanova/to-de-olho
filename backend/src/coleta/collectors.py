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


def _api_key_configured(key: str) -> bool:
    if not key or not key.strip():
        return False
    placeholders = {
        "your_newsapi_org_key_here",
        "your_gnews_io_key_here",
        "change_this",
    }
    lowered = key.strip().lower()
    return not any(p in lowered for p in placeholders)


async def collect_from_newsapi(query: str, page_size: int = 20) -> list[dict]:
    """Collect news articles from NewsAPI.org."""
    if not _api_key_configured(settings.news_api_key):
        logger.info("NEWS_API_KEY not configured, skipping NewsAPI")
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
    if not _api_key_configured(settings.gnews_api_key):
        logger.info("GNEWS_API_KEY not configured, skipping GNews")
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
    "CNN Brasil": "https://www.cnnbrasil.com.br/feed/",
    "UOL Notícias": "https://rss.uol.com.br/feed/noticias.xml",
    "R7": "https://noticias.r7.com/feed.xml",
    "Valor Econômico": "https://pox.globo.com/rss/valor/",
    "Metrópoles": "https://www.metropoles.com/feed",
    "Correio Braziliense": "https://www.correiobraziliense.com.br/rss.xml",
    "InfoMoney": "https://www.infomoney.com.br/feed/",
    "Congresso em Foco": "https://congressoemfoco.uol.com.br/feed/",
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


async def collect_from_google_news_rss(query: str, max_results: int = 20) -> list[dict]:
    """Busca via feed RSS público do Google News (sem API key)."""
    from urllib.parse import quote_plus

    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    content = await _get_text_with_retry(url)
    if not content:
        return []

    articles: list[dict] = []
    try:
        feed = feedparser.parse(content)
        for entry in feed.entries[:max_results]:
            title = entry.get("title", "")
            link = entry.get("link", "")
            if not title or not link:
                continue
            summary = entry.get("summary", "") or title
            source = entry.get("source", {}).get("title") if isinstance(entry.get("source"), dict) else "Google News"
            articles.append({
                "titulo": title,
                "url": link,
                "autor": source,
                "fonte_nome": source or "Google News",
                "data_publicacao": _parse_feed_date(entry),
                "conteudo_completo": summary,
                "resumo": summary[:500],
                "imagem_url": _extract_image(entry),
                "coletado_por": "google_news_rss",
            })
    except Exception as exc:
        logger.warning("Google News RSS parse error: %s", exc)
    return articles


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


def _generate_mock_news(query: str, source: str, count: int) -> list[dict]:
    import random
    from datetime import date, timedelta
    import hashlib

    fontes = ["G1", "Folha de S.Paulo", "Estadão", "CNN Brasil", "UOL", "O Globo", "Poder360"]
    temas_templates = [
        # Positivos
        {
            "titulo": "Novos investimentos anunciados por {query} prometem impulsionar a economia regional",
            "resumo": "Em coletiva de imprensa, {query} detalhou os novos projetos e a previsão de forte melhoria na infraestrutura local nos próximos meses. A iniciativa conta com amplo apoio da comunidade e do setor privado, buscando excelência e inovação.",
            "autor": "Mariana Santos",
        },
        {
            "titulo": "Reconhecimento: Projeto de educação liderado por {query} recebe destaque nacional",
            "resumo": "O programa inovador focado em escolas da rede pública idealizado por {query} foi homenageado em premiação federal. O resultado aponta grande avanço pedagógico e sucesso absoluto na implementação das melhorias de ensino.",
            "autor": "Carlos Oliveira",
        },
        {
            "titulo": "Parceria estratégica com {query} traz benefícios significativos para a saúde municipal",
            "resumo": "Graças à intermediação de {query}, novos convênios com hospitais foram firmados hoje. A população terá acesso facilitado a exames complexos, representando uma grande conquista de gestão e eficiência administrativa.",
            "autor": "Beatriz Lima",
        },
        # Negativos
        {
            "titulo": "Denúncia de irregularidades em licitação aponta suspeita sobre gestão de {query}",
            "resumo": "O Ministério Público iniciou investigação formal para apurar suposto desvio e fraude em contrato público associado a {query}. O escândalo envolve indícios de improbidade administrativa e possível superfaturamento.",
            "autor": "Roberto Silva",
        },
        {
            "titulo": "Instabilidade: Críticas a decisões recentes de {query} geram polêmica e protestos",
            "resumo": "Declarações polêmicas de {query} causaram repercussão negativa imediata nas redes sociais e reações de opositores. Críticos apontam falta de transparência e cobram esclarecimentos urgentes sobre o processo decisório.",
            "autor": "Lucas Mendes",
        },
        # Neutros
        {
            "titulo": "{query} participa de debate sobre segurança pública na câmara municipal",
            "resumo": "Em sessão plenária, {query} discutiu propostas de policiamento comunitário e novas câmeras de vigilância. O debate reuniu parlamentares de vários partidos para analisar as estatísticas de violência urbana na região.",
            "autor": "Fernanda Souza",
        },
        {
            "titulo": "Agenda oficial: {query} realiza visitas a obras de infraestrutura no centro urbano",
            "resumo": "{query} acompanhou o andamento do recapeamento de vias públicas esta manhã. A equipe técnica detalhou o cronograma e os desvios de trânsito planejados para as próximas semanas.",
            "autor": "Juliana Costa",
        }
    ]

    articles = []
    # Seed based on query and source to have reproducible but distinct sets
    query_hash = int(hashlib.md5(f"{query}_{source}".encode()).hexdigest(), 16)
    rng = random.Random(query_hash)

    templates = list(temas_templates)
    rng.shuffle(templates)

    generated_count = min(count, len(templates))
    for i in range(generated_count):
        tpl = templates[i]
        title = tpl["titulo"].format(query=query)
        summary = tpl["resumo"].format(query=query)
        url_hash = hashlib.md5(f"{query}_{source}_{i}".encode()).hexdigest()[:10]
        url = f"https://www.simulado-noticias.com.br/{source}/{url_hash}"
        pub_date = date.today() - timedelta(days=i)

        articles.append({
            "titulo": title,
            "url": url,
            "autor": tpl["autor"],
            "fonte_nome": rng.choice(fontes),
            "data_publicacao": pub_date,
            "conteudo_completo": summary,
            "resumo": summary,
            "imagem_url": f"https://picsum.photos/seed/{url_hash}/600/400",
            "coletado_por": f"mock_{source}",
        })

    return articles

