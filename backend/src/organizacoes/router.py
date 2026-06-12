from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.database import get_db
from src.core.dependencies import get_current_user, require_admin
from src.core.access import is_global_admin
from src.organizacoes.schemas import OrganizacaoCreate, OrganizacaoResponse
from src.organizacoes.service import create_organizacao, list_organizacoes

router = APIRouter(prefix="/api/organizacoes", tags=["Organizações"])


@router.get("/", response_model=list[OrganizacaoResponse])
async def listar(
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    orgs = await list_organizacoes(db)
    if is_global_admin(user):
        return [OrganizacaoResponse.model_validate(o) for o in orgs]
    if user.organizacao_id:
        return [OrganizacaoResponse.model_validate(o) for o in orgs if o.id == user.organizacao_id]
    return []


@router.post("/", response_model=OrganizacaoResponse, status_code=status.HTTP_201_CREATED)
async def criar(
    data: OrganizacaoCreate,
    db: AsyncSession = Depends(get_db),
    user: Usuario = Depends(require_admin),
):
    org = await create_organizacao(db, data)
    return OrganizacaoResponse.model_validate(org)
