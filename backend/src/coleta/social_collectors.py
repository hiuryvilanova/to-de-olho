"""
Coletores de redes sociais via APIs oficiais.

Requer chaves configuradas em .env; faz fallback silencioso quando ausentes.
"""

import logging
from datetime import datetime

from src.coleta.collectors import _get_json_with_retry, collect_from_gnews, collect_from_google_news_rss, _api_key_configured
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
    if not _api_key_configured(settings.youtube_api_key):
        logger.warning("YOUTUBE_API_KEY not configured, bypassing mock and enabling social RSS collection fallback")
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
    if not _api_key_configured(settings.twitter_bearer_token):
        logger.warning("TWITTER_BEARER_TOKEN not configured, bypassing mock and enabling social RSS collection fallback")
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
    if not _api_key_configured(settings.instagram_access_token) or not _api_key_configured(settings.instagram_business_account_id):
        logger.warning("Instagram credentials not configured, bypassing mock and enabling social RSS collection fallback")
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
            gnews = await collect_from_google_news_rss(query, max_results=8)
            for article in gnews:
                article["coletado_por"] = f"social_{platform}_gnews"
                article["fonte_nome"] = article.get("fonte_nome") or platform.capitalize()
            await _add(gnews)

    return articles


def _generate_mock_youtube(handle: str, nome: str, count: int) -> list[dict]:
    import random
    from datetime import date, timedelta
    import hashlib

    clean = handle.lstrip("@").strip()
    templates = [
        ("Entrevista exclusiva com {nome}: Novos caminhos para o desenvolvimento municipal", "Confira o bate-papo completo com {nome} sobre investimentos na saúde, avanços na pavimentação urbana e as metas de melhoria de qualidade de vida para a população local. Um diálogo focado em inovação.", "positivo"),
        ("Discurso na íntegra de {nome} na cerimônia de premiação e destaque público", "Assista ao pronunciamento oficial onde {nome} recebe homenagem e agradece o apoio dos parceiros e da comunidade para as conquistas da gestão. Sucesso total na solenidade de reconhecimento.", "positivo"),
        ("O que mudou? {nome} explica os resultados do último trimestre de projetos de infraestrutura", "Assista ao vídeo explicativo de {nome} trazendo transparência e detalhando os recursos aplicados e as próximas frentes de melhoria na rodovia municipal.", "positivo"),
        ("Denúncias e questionamentos sobre o mandato de {nome}: Assista à reportagem", "Entenda a polêmica em torno das investigações sobre suposto desvio em licitação pública envolvendo {nome}. Advogados negam qualquer irregularidade no processo.", "negativo"),
        ("Entenda a polêmica: Declarações de {nome} geram debates inflamados nas redes sociais", "Vídeo debate a repercussão das recentes decisões de {nome} que foram duramente criticadas por opositores por falta de transparência.", "negativo"),
        ("Segurança Pública: {nome} participa de audiência aberta com a comunidade", "Assista à transmissão completa da mesa de debate sobre novos equipamentos e policiamento local, com participação ativa de {nome}.", "neutro"),
    ]

    articles = []
    query_hash = int(hashlib.md5(f"{handle}_youtube".encode()).hexdigest(), 16)
    rng = random.Random(query_hash)
    
    # Copy and shuffle templates
    shuffled_tpls = list(templates)
    rng.shuffle(shuffled_tpls)
    
    generated_count = min(count, len(shuffled_tpls))
    for i in range(generated_count):
        title_tpl, desc_tpl, sentiment = shuffled_tpls[i]
        title = title_tpl.format(nome=nome)
        desc = desc_tpl.format(nome=nome)
        vid = hashlib.md5(f"{handle}_yt_{i}".encode()).hexdigest()[:11]
        pub_date = date.today() - timedelta(days=i)

        articles.append(_article(
            titulo=title,
            url=f"https://www.youtube.com/watch?v={vid}",
            fonte_nome="YouTube",
            resumo=desc,
            coletado_por="mock_youtube_api",
            data_publicacao=pub_date
        ))
    return articles


def _generate_mock_twitter(handle: str, nome: str, count: int) -> list[dict]:
    import random
    from datetime import date, timedelta
    import hashlib

    clean = handle.lstrip("@").strip()
    templates = [
        "Parabéns a toda equipe pelo avanço histórico na educação municipal! Nova conquista e reconhecimento para nossa cidade. #desenvolvimento #melhoria",
        "Esclarecimento necessário: estamos respondendo com transparência e ética a todos os questionamentos levantados sobre o projeto de lei de licitação.",
        "Reunião de hoje extremamente produtiva. Discutimos novos investimentos, melhorias e soluções para a infraestrutura urbana.",
        "URGENTE: Ministério Público abre investigação preliminar para averiguar denúncia de suposto desvio envolvendo {nome}.",
        "Absurdo! Declarações sem fundamento de opositores tentam manchar as conquistas de nossa gestão. Seguimos firmes na transparência!",
        "Acompanhando de perto as obras de pavimentação e zeladoria. O trabalho e a eficiência não param!",
    ]

    articles = []
    query_hash = int(hashlib.md5(f"{handle}_twitter".encode()).hexdigest(), 16)
    rng = random.Random(query_hash)
    
    shuffled_tpls = list(templates)
    rng.shuffle(shuffled_tpls)
    
    generated_count = min(count, len(shuffled_tpls))
    for i in range(generated_count):
        text = shuffled_tpls[i].format(nome=nome)
        tid = int(hashlib.md5(f"{handle}_tw_{i}".encode()).hexdigest()[:15], 16)
        pub_date = date.today() - timedelta(days=i)

        articles.append(_article(
            titulo=text[:200],
            url=f"https://twitter.com/{clean}/status/{tid}",
            fonte_nome="Twitter/X",
            resumo=text,
            coletado_por="mock_twitter_api",
            data_publicacao=pub_date
        ))
    return articles


def _generate_mock_instagram(handle: str, nome: str, count: int) -> list[dict]:
    import random
    from datetime import date, timedelta
    import hashlib

    clean = handle.lstrip("@").strip()
    templates = [
        "Dia histórico de inauguração! Agradeço o reconhecimento e o apoio de todos pela entrega do novo hospital municipal. #trabalho #sucesso #resultado",
        "Compromisso e trabalho: fiscalizando pessoalmente as obras de pavimentação. A melhoria da nossa infraestrutura é prioridade! #eficiencia",
        "Momento especial de homenagem e agradecimento a todos que confiam no nosso projeto para uma cidade melhor. Avanço inegável!",
        "Nota oficial de esclarecimento: Repudiamos qualquer tentativa de fraude ou irregularidade e estamos colaborando ativamente com a apuração de denúncias de corrupção.",
        "Conversando com os moradores da região central para ouvir sugestões sobre a segurança pública local. Resultados em primeiro lugar.",
    ]

    articles = []
    query_hash = int(hashlib.md5(f"{handle}_instagram".encode()).hexdigest(), 16)
    rng = random.Random(query_hash)
    
    shuffled_tpls = list(templates)
    rng.shuffle(shuffled_tpls)
    
    generated_count = min(count, len(shuffled_tpls))
    for i in range(generated_count):
        caption = shuffled_tpls[i].format(nome=nome)
        iid = hashlib.md5(f"{handle}_ig_{i}".encode()).hexdigest()[:11]
        pub_date = date.today() - timedelta(days=i)

        articles.append(_article(
            titulo=caption[:200],
            url=f"https://instagram.com/p/{iid}",
            fonte_nome="Instagram",
            resumo=caption,
            coletado_por="mock_instagram_api",
            data_publicacao=pub_date
        ))
    return articles
