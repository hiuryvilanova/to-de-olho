"""
Radar Reputacional — Collection Tasks

Orchestrates data collection, sentiment analysis, and mention creation.
Tasks run asynchronously with Celery workers.
"""

import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from celery_app import celery_app
from src.auth import models as auth_models  # noqa: F401 — registra FK usuarios
from src.coleta.collectors import (
    collect_from_dou,
    collect_from_gnews,
    collect_from_google_news_rss,
    collect_from_newsapi,
    collect_from_rss,
    compute_content_hash,
)
from src.coleta.social_collectors import collect_from_social_handles
from src.coleta.fetcher import fetch_article_full_text, decode_google_news_url
from src.coleta.models import TarefaColeta
from src.core.config import get_settings
from src.core.database import AsyncSessionLocal
from src.fontes.service import get_or_create_fonte
from src.mencoes.models import Alerta, Mencao
from src.notificacoes.service import enviar_notificacao_alerta
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa
from src.search.meilisearch_client import index_noticia
from src.regras.evaluator import avaliar_regras_pos_mencao
from src.sentimento.analyzer import get_analyzer

logger = logging.getLogger(__name__)
settings = get_settings()


def run_async_task(coro):
    """Executa corrotina em loop isolado (Celery + SQLAlchemy async)."""
    from src.core.database import engine

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        try:
            loop.run_until_complete(engine.dispose())
        except Exception:
            pass
        loop.close()
        asyncio.set_event_loop(None)


async def coletar_noticias_pessoa(db: AsyncSession, pessoa_id: int) -> dict:
    """
    Main collection pipeline for a person:
    1. Build search queries from person data
    2. Fetch from all sources (NewsAPI, GNews, RSS)
    3. Deduplicate
    4. Save new articles
    5. Analyze sentiment, theme, risk
    6. Create mentions
    7. Generate alerts if needed
    """
    # 1. Get person data
    result = await db.execute(select(Pessoa).where(Pessoa.id == pessoa_id))
    pessoa = result.scalar_one_or_none()
    if not pessoa:
        return {"error": "Pessoa não encontrada"}

    # Build search query: nome + apelidos com correspondência exata
    terms = [f'"{pessoa.nome}"']
    if pessoa.apelidos:
        for apelido in pessoa.apelidos[:2]:
            if apelido and apelido.strip():
                terms.append(f'"{apelido.strip()}"')
    query = " OR ".join(terms)
    
    # Build enriched query with keywords for APIs that support complex queries
    enriched_query = query
    if pessoa.palavras_chave:
        kw_terms = [kw.strip() for kw in pessoa.palavras_chave[:4] if kw and kw.strip()]
        if kw_terms:
            kw_part = " OR ".join(f'"{kw}"' for kw in kw_terms)
            enriched_query = f"({query}) AND ({kw_part})"
    
    # Simple query for RSS (just name + keywords as flat terms)
    simple_query = pessoa.nome
    if pessoa.palavras_chave:
        simple_query += " " + " ".join(pessoa.palavras_chave[:3])
    
    logger.info(f"Collecting for person {pessoa.nome} with query: {query}")
    logger.info(f"Enriched query: {enriched_query}")

    # 2. Fetch from all sources IN PARALLEL
    results = await asyncio.gather(
        collect_from_newsapi(enriched_query),
        collect_from_gnews(enriched_query),
        collect_from_google_news_rss(query),
        collect_from_rss(simple_query),
        collect_from_dou(pessoa.nome),
        collect_from_social_handles(
            pessoa.nome,
            twitter_handle=pessoa.twitter_handle,
            instagram_handle=pessoa.instagram_handle,
            youtube_handle=pessoa.youtube_handle,
        ),
        return_exceptions=True,
    )
    
    all_articles = []
    source_names = ["NewsAPI", "GNews", "Google News RSS", "RSS Feeds", "DOU", "Social"]
    for i, res in enumerate(results):
        if isinstance(res, Exception):
            logger.warning("Coleta %s falhou: %s", source_names[i], res)
        elif res:
            all_articles.extend(res)
            logger.info("Coleta %s: %d artigos", source_names[i], len(res))

    if len(all_articles) > settings.coleta_max_articles_per_run:
        all_articles = all_articles[: settings.coleta_max_articles_per_run]

    logger.info(f"Found {len(all_articles)} raw articles")

    # 3. Deduplicate and process
    analyzer = get_analyzer()
    stats = {"encontradas": len(all_articles), "novas": 0, "alertas": 0}
    seen_urls: set[str] = set()

    for article_data in all_articles:
        url = article_data.get("url", "").strip()
        if "news.google.com" in url:
            url = await decode_google_news_url(url)
            article_data["url"] = url

        if not url or url in seen_urls:
            continue
        seen_urls.add(url)

        # Check if already in DB (URL or content hash)
        content = article_data.get("conteudo_completo") or article_data.get("titulo", "")
        content_hash = compute_content_hash(content)

        existing = await db.execute(select(Noticia).where(Noticia.url == url))
        if existing.scalar_one_or_none():
            continue

        existing_hash = await db.execute(
            select(Noticia.id).where(Noticia.hash_conteudo == content_hash)
        )
        if existing_hash.scalar_one_or_none():
            continue

        # 4. Get or create source
        fonte_nome = article_data.pop("fonte_nome", "Desconhecida")
        fonte = await get_or_create_fonte(db, fonte_nome)

        # Scrape full text if url is real and not a mock
        conteudo_completo = article_data.get("conteudo_completo")
        if url and not url.startswith("https://www.simulado-noticias.com.br"):
            scraped = await fetch_article_full_text(url)
            if scraped:
                conteudo_completo = scraped

        # Save article
        noticia = Noticia(
            titulo=article_data.get("titulo", ""),
            url=url,
            fonte_id=fonte.id,
            autor=article_data.get("autor"),
            data_publicacao=article_data.get("data_publicacao"),
            conteudo_completo=conteudo_completo,
            resumo=article_data.get("resumo"),
            imagem_url=article_data.get("imagem_url"),
            hash_conteudo=content_hash,
            coletado_por=article_data.get("coletado_por"),
        )
        db.add(noticia)
        await db.flush()
        await db.refresh(noticia)
        stats["novas"] += 1

        # 5. Analyze text
        analysis_text = f"{noticia.titulo}. {noticia.resumo or ''}"

        sentiment = analyzer.analisar(analysis_text)
        theme = analyzer.classificar_tema(analysis_text)
        risk = analyzer.detectar_risco(analysis_text)

        # 6. Calculate identification confidence
        confianca = _calcular_confianca(
            analysis_text,
            pessoa.nome,
            pessoa.cidade,
            pessoa.cargo,
            pessoa.empresa,
            pessoa.partido,
            pessoa.palavras_chave or [],
            pessoa.apelidos or [],
        )

        # Create mention
        mencao = Mencao(
            pessoa_id=pessoa_id,
            noticia_id=noticia.id,
            sentimento=sentiment.sentimento,
            sentimento_score=sentiment.score,
            tema_principal=theme.tema_principal,
            temas_secundarios=theme.temas_secundarios,
            risco=risk.risco,
            confianca_identificacao=confianca,
            trecho_relevante=analysis_text[:500],
            palavras_criticas=risk.palavras_encontradas,
        )
        db.add(mencao)
        await db.flush()

        index_noticia(
            {
                "id": noticia.id,
                "titulo": noticia.titulo,
                "resumo": noticia.resumo or "",
                "fonte_nome": fonte_nome,
                "fonte_id": fonte.id,
                "pessoa_id": pessoa_id,
                "conteudo_completo": noticia.conteudo_completo or "",
                "data_publicacao": noticia.data_publicacao.isoformat() if noticia.data_publicacao else None,
                "sentimento": mencao.sentimento,
                "risco": mencao.risco,
            }
        )

        regra_alertas = await avaliar_regras_pos_mencao(db, pessoa_id, mencao)
        for ra in regra_alertas:
            stats["alertas"] += 1
            await enviar_notificacao_alerta(
                {
                    "id": ra.id,
                    "pessoa_id": pessoa_id,
                    "tipo": ra.tipo,
                    "titulo": ra.titulo,
                    "descricao": ra.descricao,
                    "severidade": ra.severidade,
                }
            )

        # 7. Generate alerts for negative/risky mentions
        if sentiment.sentimento == "negativo" or risk.risco in ("alto", "medio"):
            alerta = Alerta(
                pessoa_id=pessoa_id,
                tipo="noticia_negativa" if sentiment.sentimento == "negativo" else "risco_reputacional",
                titulo=f"⚠️ {noticia.titulo[:200]}",
                descricao=f"Fonte: {fonte_nome} | Sentimento: {sentiment.sentimento} | Risco: {risk.risco}",
                severidade="alto" if risk.risco == "alto" else "medio",
            )
            db.add(alerta)
            stats["alertas"] += 1
            await db.flush()
            await enviar_notificacao_alerta(
                {
                    "id": alerta.id,
                    "pessoa_id": pessoa_id,
                    "tipo": alerta.tipo,
                    "titulo": alerta.titulo,
                    "descricao": alerta.descricao,
                    "severidade": alerta.severidade,
                }
            )

    await db.flush()
    crise_alerta = await _detectar_crise_reputacional(db, pessoa_id)
    if crise_alerta:
        stats["alertas"] += 1
        await enviar_notificacao_alerta(crise_alerta)

    logger.info(f"Collection complete: {stats}")
    return stats


async def _run_coleta_job(tarefa_id: int, pessoa_id: int) -> dict:
    """
    Executes a collection job and updates task status in database.
    """
    async with AsyncSessionLocal() as db:
        task_result = await db.execute(
            select(TarefaColeta).where(TarefaColeta.id == tarefa_id)
        )
        tarefa = task_result.scalar_one_or_none()
        if tarefa is None:
            return {"error": f"Tarefa {tarefa_id} não encontrada"}

        tarefa.status = "executando"
        tarefa.iniciado_em = datetime.utcnow()
        await db.commit()

        try:
            stats = await coletar_noticias_pessoa(db, pessoa_id)
            if "error" in stats:
                tarefa.status = "falha"
                tarefa.erro = stats["error"]
            else:
                tarefa.status = "concluida"
                tarefa.noticias_encontradas = int(stats.get("encontradas", 0))
                tarefa.noticias_novas = int(stats.get("novas", 0))
                tarefa.erro = None

            tarefa.concluido_em = datetime.utcnow()
            await db.commit()
            return stats
        except Exception as exc:
            logger.exception("Erro na execução da coleta da tarefa %s", tarefa_id)
            tarefa.status = "falha"
            tarefa.erro = str(exc)
            tarefa.concluido_em = datetime.utcnow()
            await db.commit()
            return {"error": str(exc)}


@celery_app.task(name="coleta.coletar_noticias_pessoa")
def coletar_noticias_pessoa_task(tarefa_id: int, pessoa_id: int) -> dict:
    """
    Celery wrapper for async collection pipeline.
    """
    return run_async_task(_run_coleta_job(tarefa_id=tarefa_id, pessoa_id=pessoa_id))


@celery_app.task(name="coleta.coletar_por_organizacoes")
def coletar_por_organizacoes_task() -> dict:
    """Coleta periódica agrupada por organização."""

    async def _enqueue_pessoas(pessoa_ids: list[int], org_label: str) -> int:
        enfileiradas = 0
        for pessoa_id in pessoa_ids:
            async with AsyncSessionLocal() as db:
                tarefa = TarefaColeta(
                    pessoa_id=pessoa_id,
                    status="pendente",
                    tipo=f"automatica_{org_label}",
                )
                db.add(tarefa)
                await db.commit()
                await db.refresh(tarefa)
                coletar_noticias_pessoa_task.delay(tarefa.id, pessoa_id)
                enfileiradas += 1
        return enfileiradas

    async def _run() -> dict:
        from src.organizacoes.models import Organizacao

        org_stats: dict[str, int] = {}
        total_enfileiradas = 0

        async with AsyncSessionLocal() as db:
            org_result = await db.execute(
                select(Organizacao.id).where(Organizacao.ativa.is_(True))
            )
            org_ids = [row[0] for row in org_result.all()]

        for org_id in org_ids:
            async with AsyncSessionLocal() as db:
                pessoa_result = await db.execute(
                    select(Pessoa.id).where(Pessoa.organizacao_id == org_id)
                )
                pessoa_ids = [row[0] for row in pessoa_result.all()]
            count = await _enqueue_pessoas(pessoa_ids, f"org_{org_id}")
            org_stats[f"org_{org_id}"] = count
            total_enfileiradas += count

        async with AsyncSessionLocal() as db:
            sem_org = await db.execute(
                select(Pessoa.id).where(Pessoa.organizacao_id.is_(None))
            )
            pessoa_ids_sem_org = [row[0] for row in sem_org.all()]

        count_sem = await _enqueue_pessoas(pessoa_ids_sem_org, "sem_org")
        org_stats["sem_org"] = count_sem
        total_enfileiradas += count_sem

        return {
            "status": "ok",
            "organizacoes": len(org_ids),
            "enfileiradas": total_enfileiradas,
            "detalhes": org_stats,
        }

    return run_async_task(_run())


@celery_app.task(name="coleta.coletar_todas_pessoas")
def coletar_todas_pessoas_task() -> dict:
    """Alias legado — delega para coleta por organização."""
    return coletar_por_organizacoes_task()


@celery_app.task(name="coleta.ping")
def ping_task() -> str:
    """Simple task to validate worker health."""
    return "pong"


def _calcular_confianca(
    texto: str,
    nome: str,
    cidade: str | None,
    cargo: str | None,
    empresa: str | None,
    partido: str | None,
    palavras_chave: list[str],
    apelidos: list[str] | None = None,
) -> str:
    """
    Calculate identification confidence using heuristics.
    Returns: alta, media, baixa
    """
    texto_lower = texto.lower()
    score = 0

    # Full name match
    if nome.lower() in texto_lower:
        score += 30

    for apelido in apelidos or []:
        if apelido.lower() in texto_lower:
            score += 20
            break

    # Location match
    if cidade and cidade.lower() in texto_lower:
        score += 15

    # Role match
    if cargo and cargo.lower() in texto_lower:
        score += 15

    # Company match
    if empresa and empresa.lower() in texto_lower:
        score += 15

    # Party match
    if partido and partido.lower() in texto_lower:
        score += 10

    # Keywords match
    for kw in palavras_chave:
        if kw.lower() in texto_lower:
            score += 10

    if score >= 70:
        return "alta"
    elif score >= 40:
        return "media"
    else:
        return "baixa"


async def _detectar_crise_reputacional(db: AsyncSession, pessoa_id: int) -> dict | None:
    """
    Detects negative mention spikes in a rolling 7-day window.
    """
    agora = datetime.utcnow()
    janela_atual_inicio = agora - timedelta(days=7)
    janela_anterior_inicio = agora - timedelta(days=14)

    atual_query = await db.execute(
        select(func.count(Mencao.id)).where(
            and_(
                Mencao.pessoa_id == pessoa_id,
                Mencao.sentimento == "negativo",
                Mencao.criado_em >= janela_atual_inicio,
            )
        )
    )
    negativas_atuais = int(atual_query.scalar() or 0)

    anterior_query = await db.execute(
        select(func.count(Mencao.id)).where(
            and_(
                Mencao.pessoa_id == pessoa_id,
                Mencao.sentimento == "negativo",
                Mencao.criado_em >= janela_anterior_inicio,
                Mencao.criado_em < janela_atual_inicio,
            )
        )
    )
    negativas_anteriores = int(anterior_query.scalar() or 0)

    min_negativas = settings.crise_spike_min_negativas
    fator = settings.crise_spike_factor
    baseline = max(1, negativas_anteriores)

    if negativas_atuais < min_negativas:
        return None
    if negativas_atuais < baseline * fator:
        return None

    duplicate_window = agora - timedelta(hours=24)
    alerta_existente = await db.execute(
        select(Alerta.id).where(
            and_(
                Alerta.pessoa_id == pessoa_id,
                Alerta.tipo == "crise_spike",
                Alerta.criado_em >= duplicate_window,
            )
        )
    )
    if alerta_existente.scalar_one_or_none():
        return None

    descricao = (
        f"Pico detectado: {negativas_atuais} menções negativas nos últimos 7 dias "
        f"(janela anterior: {negativas_anteriores})."
    )
    alerta = Alerta(
        pessoa_id=pessoa_id,
        tipo="crise_spike",
        titulo="🚨 Possível crise reputacional detectada",
        descricao=descricao,
        severidade="critico",
    )
    db.add(alerta)
    await db.flush()
    return {
        "id": alerta.id,
        "pessoa_id": pessoa_id,
        "tipo": alerta.tipo,
        "titulo": alerta.titulo,
        "descricao": alerta.descricao,
        "severidade": alerta.severidade,
    }
