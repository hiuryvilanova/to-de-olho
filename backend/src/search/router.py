from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.dependencies import require_admin
from src.search.backfill import backfill_noticias_index

router = APIRouter(prefix="/api/search", tags=["Busca"])


@router.post("/backfill")
async def backfill_meilisearch(
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_admin),
):
    """Reindexa notícias no Meilisearch (admin)."""
    result = await backfill_noticias_index(db)
    return {"message": "Reindexação concluída", **result}
