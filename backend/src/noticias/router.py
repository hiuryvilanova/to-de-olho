"""
Radar Reputacional — Noticias Router
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import get_accessible_noticia_ids
from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.noticias.schemas import NoticiaListResponse, NoticiaResponse
from src.noticias.service import list_noticias

router = APIRouter(prefix="/api/noticias", tags=["Notícias"])


@router.get("/", response_model=NoticiaListResponse)
async def listar_noticias(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    fonte_id: int | None = None,
    sentimento: str | None = None,
    risco: str | None = None,
    search: str | None = None,
    sort_by: str | None = "data_publicacao:desc",
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """List news articles scoped to the user's accessible people, with filters and ordering."""
    noticia_ids = await get_accessible_noticia_ids(db, user)
    items, total = await list_noticias(
        db,
        page,
        per_page,
        fonte_id,
        sentimento=sentimento,
        risco=risco,
        search=search,
        sort_by=sort_by,
        noticia_ids=noticia_ids,
    )
    return NoticiaListResponse(
        items=[NoticiaResponse(**item) for item in items],
        total=total,
        page=page,
        per_page=per_page,
    )
