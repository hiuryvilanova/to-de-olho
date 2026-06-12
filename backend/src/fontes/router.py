"""
Radar Reputacional — Fontes Router
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.database import get_db
from src.core.dependencies import get_current_user, require_admin
from src.fontes.schemas import (
    FonteCreate,
    FonteListResponse,
    FonteRankingItem,
    FonteResponse,
    FonteUpdate,
)
from src.fontes.service import (
    aplicar_pesos_sugeridos,
    create_fonte,
    get_fonte,
    get_fontes_ranking_dinamico,
    list_fontes,
    seed_fontes,
    update_fonte,
)

router = APIRouter(prefix="/api/fontes", tags=["Fontes"])


@router.get("/", response_model=FonteListResponse)
async def listar_fontes(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """List all registered news sources."""
    items, total = await list_fontes(db)
    return FonteListResponse(
        items=[FonteResponse.model_validate(f) for f in items],
        total=total,
    )


@router.post("/", response_model=FonteResponse, status_code=status.HTTP_201_CREATED)
async def criar_fonte(
    data: FonteCreate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    """Register a new news source (admin only)."""
    fonte = await create_fonte(db, data)
    return FonteResponse.model_validate(fonte)


@router.get("/{fonte_id}", response_model=FonteResponse)
async def obter_fonte(
    fonte_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Get details of a specific source."""
    fonte = await get_fonte(db, fonte_id)
    if not fonte:
        raise HTTPException(status_code=404, detail="Fonte não encontrada")
    return FonteResponse.model_validate(fonte)


@router.put("/{fonte_id}", response_model=FonteResponse)
async def atualizar_fonte(
    fonte_id: int,
    data: FonteUpdate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    """Update a source's details (admin only)."""
    fonte = await get_fonte(db, fonte_id)
    if not fonte:
        raise HTTPException(status_code=404, detail="Fonte não encontrada")
    updated = await update_fonte(db, fonte, data)
    return FonteResponse.model_validate(updated)


@router.post("/seed", status_code=status.HTTP_200_OK)
async def popular_fontes(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    """Seed the database with known Brazilian news sources (admin only)."""
    count = await seed_fontes(db)
    return {"message": f"{count} fontes cadastradas com sucesso"}


@router.get("/ranking/dinamico", response_model=list[FonteRankingItem])
async def ranking_dinamico_fontes(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Return dynamic source ranking based on mention quality and risk."""
    return await get_fontes_ranking_dinamico(db)


@router.post("/ranking/aplicar-sugestoes", status_code=status.HTTP_200_OK)
async def aplicar_sugestoes_ranking(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    """Apply suggested dynamic weights to sources (admin only)."""
    return await aplicar_pesos_sugeridos(db)
