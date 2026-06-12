"""
Radar Reputacional — Article Text Scraper

Fetches and cleans the full-text body of news articles.
"""

import logging
import json
import urllib.parse
import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT_SECONDS = 15
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


async def decode_google_news_url(google_rss_url: str) -> str:
    """
    Decodifica as URLs do Google News (no formato news.google.com/rss/articles/CBMi...)
    para a URL real de destino usando o endpoint batchexecute.
    """
    if not google_rss_url or "news.google.com" not in google_rss_url:
        return google_rss_url

    try:
        url_parsed = urllib.parse.urlparse(google_rss_url)
        guid = url_parsed.path.replace('/rss/articles/', '').replace('/articles/', '').replace('/read/', '')
        if "?" in guid:
            guid = guid.split("?")[0]

        headers = {
            'User-Agent': USER_AGENT
        }

        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
            resp = await client.get(google_rss_url, headers=headers)
            if resp.status_code != 200:
                return google_rss_url

            soup = BeautifulSoup(resp.text, 'html.parser')
            c_wiz = soup.select_one('c-wiz[data-p]')
            if not c_wiz:
                return google_rss_url

            data_p = c_wiz.get('data-p')
            if not data_p:
                return google_rss_url

            data_p_cleaned = data_p.replace('%.@.', '["garturlreq",')
            obj = json.loads(data_p_cleaned)

            param = json.dumps(obj[:-6] + obj[-2:])
            payload_data = [[['Fbv4je', param, None, 'generic']]]
            payload = urllib.parse.urlencode({
                'f.req': json.dumps(payload_data)
            })

            headers_post = {
                'content-type': 'application/x-www-form-urlencoded;charset=UTF-8',
                'user-agent': USER_AGENT
            }

            url_execute = "https://news.google.com/_/DotsSplashUi/data/batchexecute"
            post_resp = await client.post(url_execute, data=payload, headers=headers_post)
            if post_resp.status_code != 200:
                return google_rss_url

            res_text = post_resp.text
            clean_text = res_text.replace(")]}'\n", "")
            data = json.loads(clean_text)

            array_string = data[0][2]
            decoded_data = json.loads(array_string)
            decoded_url = decoded_data[1]
            return decoded_url

    except Exception as exc:
        logger.warning("Erro ao decodificar URL do Google News %s: %s", google_rss_url, exc)

    return google_rss_url


async def fetch_article_full_text(url: str) -> str | None:
    """
    Accesses the original URL of a news article, downloads the HTML,
    and extracts the clean text body of the post.
    """
    if not url or not url.startswith("http"):
        return None

    # Skip social media redirect and common platform domains that require complex authentication
    skip_domains = [
        "twitter.com", "x.com", "instagram.com", "youtube.com",
        "t.co", "facebook.com", "linkedin.com"
    ]
    if any(domain in url.lower() for domain in skip_domains):
        return None

    try:
        headers = {"User-Agent": USER_AGENT}
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
            response = await client.get(url, headers=headers)
            if response.status_code != 200:
                logger.warning("Failed to fetch page %s: Status %s", url, response.status_code)
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            # Remove noise elements
            for element in soup(["script", "style", "nav", "footer", "header", "aside", "form", "iframe", "noscript"]):
                element.decompose()

            # Try common article containers
            article_body = None
            selectors = [
                "article",
                ".article-content",
                ".content",
                ".materia-conteudo",
                ".post-content",
                ".materia-texto",
                "#materia",
                ".texto-materia",
                ".news-content",
                ".content-text",       # G1
                ".c-news__body",        # Folha
                ".noticia-conteudo",    # Estadão
                ".entry-content",      # WordPress-based
                ".post-entry",
                ".article-body",       # CNN Brasil
                ".text",               # R7
                "[itemprop='articleBody']",
            ]
            for selector in selectors:
                found = soup.select_one(selector)
                if found:
                    article_body = found
                    break

            if not article_body:
                article_body = soup.body

            if article_body:
                # Extract and join non-empty paragraphs
                paragraphs = [p.get_text(strip=True) for p in article_body.find_all("p")]
                # Filter out short fragments or nav links
                paragraphs = [p for p in paragraphs if len(p) > 25]
                if paragraphs:
                    # Limit to top 15 paragraphs to avoid storing massive text or log files
                    return "\n\n".join(paragraphs[:30])

    except Exception as exc:
        logger.warning("Error scraping full text from %s: %s", url, exc)

    return None
