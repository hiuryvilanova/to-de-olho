"""
Radar Reputacional — FastAPI application entrypoint.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from src.analytics.router import router as analytics_router
from src.auth.router import router as auth_router
from src.curadoria.router import router as curadoria_router
from src.organizacoes.router import router as organizacoes_router
from src.coleta.router import router as coleta_router
from src.core.config import get_settings
from src.core.csrf_middleware import CSRFMiddleware
from src.core.database import AsyncSessionLocal
from src.dashboard.router import router as dashboard_router
from src.fontes.router import router as fontes_router
from src.mencoes.router import router as mencoes_router
from src.noticias.router import router as noticias_router
from src.pessoas.router import router as pessoas_router
from src.public.router import router as public_router
from src.regras.router import router as regras_router
from src.relatorios.router import router as relatorios_router
from src.search.router import router as search_router
from src.v3.router import router as v3_router

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
)

app.add_middleware(CSRFMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(pessoas_router)
app.include_router(fontes_router)
app.include_router(noticias_router)
app.include_router(mencoes_router)
app.include_router(coleta_router)
app.include_router(dashboard_router)
app.include_router(public_router)
app.include_router(v3_router)
app.include_router(regras_router)
app.include_router(relatorios_router)
app.include_router(organizacoes_router)
app.include_router(analytics_router)
app.include_router(curadoria_router)
app.include_router(search_router)


async def _bootstrap_admin_if_needed() -> None:
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        return
    from sqlalchemy import func, select

    from src.auth.models import Usuario
    from src.core.security import hash_password
    from src.organizacoes.service import create_default_organizacao

    async with AsyncSessionLocal() as db:
        total = await db.scalar(select(func.count()).select_from(Usuario))
        if total and total > 0:
            return
        org = await create_default_organizacao(db, "Administrador")
        user = Usuario(
            nome="Administrador",
            email=settings.bootstrap_admin_email,
            senha_hash=hash_password(settings.bootstrap_admin_password),
            papel="admin",
            organizacao_id=org.id,
        )
        db.add(user)
        await db.commit()
        logger.info("Admin bootstrap criado: %s", settings.bootstrap_admin_email)


@app.on_event("startup")
async def startup_meilisearch():
    try:
        await _bootstrap_admin_if_needed()
    except Exception as exc:
        logger.warning("Bootstrap admin skipped: %s", exc)

    try:
        from src.search.meilisearch_client import ensure_index

        ensure_index()
        if settings.meilisearch_backfill_on_startup:
            from src.search.backfill import backfill_noticias_index

            async with AsyncSessionLocal() as db:
                result = await backfill_noticias_index(db)
                logger.info("Meilisearch backfill on startup: %s", result)
    except Exception as exc:
        logger.warning("Meilisearch index setup skipped: %s", exc)


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    checks: dict[str, str] = {"api": "ok"}

    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:
        checks["postgres"] = f"error: {exc}"

    try:
        import redis

        r = redis.from_url(settings.redis_url)
        r.ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = f"error: {exc}"

    try:
        import httpx

        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.meilisearch_url}/health")
            checks["meilisearch"] = "ok" if resp.status_code == 200 else "degraded"
    except Exception as exc:
        checks["meilisearch"] = f"error: {exc}"

    status = "ok" if all(v == "ok" for v in checks.values()) else "degraded"
    return {"status": status, "service": settings.app_name, "checks": checks}
