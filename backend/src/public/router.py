"""
Radar Reputacional — Public API Router
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.rate_limit import public_rate_limiter
from src.core.config import get_settings
from src.core.database import get_db
from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.pessoas.models import Pessoa

router = APIRouter(prefix="/api/public", tags=["API Pública"])
settings = get_settings()


@router.get("/stats")
async def public_stats(request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    allowed = public_rate_limiter.check(
        key=f"public:{ip}",
        max_attempts=settings.public_stats_rate_limit,
        window_seconds=settings.public_stats_window_seconds,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Limite de requisições excedido",
        )

    pessoas_total = (await db.execute(select(func.count(Pessoa.id)))).scalar() or 0
    noticias_total = (await db.execute(select(func.count(Noticia.id)))).scalar() or 0
    mencoes_total = (await db.execute(select(func.count(Mencao.id)))).scalar() or 0
    return {
        "projeto": "to-de-olho",
        "pessoas_monitoradas": pessoas_total,
        "noticias_coletadas": noticias_total,
        "mencoes_identificadas": mencoes_total,
    }
