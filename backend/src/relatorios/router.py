from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import require_pessoa_access
from src.core.database import get_db
from src.core.dependencies import get_current_user
from src.pessoas.service import get_pessoa_resumo
from src.relatorios.service import render_relatorio_pdf

router = APIRouter(prefix="/api/relatorios", tags=["Relatórios"])


@router.get("/pessoa/{pessoa_id}/pdf")
async def exportar_pdf_pessoa(
    pessoa_id: int,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    await require_pessoa_access(db, pessoa_id, user)
    resumo = await get_pessoa_resumo(db, pessoa_id)
    if not resumo:
        return Response(status_code=404)
    pdf_bytes = render_relatorio_pdf(resumo)
    filename = f"relatorio-{pessoa_id}.pdf"
    media = "application/pdf" if pdf_bytes[:4] == b"%PDF" else "text/html"
    ext = "pdf" if media == "application/pdf" else "html"
    return Response(
        content=pdf_bytes,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="relatorio-{pessoa_id}.{ext}"'},
    )
