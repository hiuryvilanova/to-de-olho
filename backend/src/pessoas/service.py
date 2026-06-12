"""
Radar Reputacional — Pessoas Service
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Usuario
from src.core.access import apply_pessoa_scope
from src.mencoes.models import Alerta, Mencao
from src.noticias.models import Noticia
from src.fontes.models import Fonte
from src.pessoas.models import Pessoa
from src.pessoas.schemas import PessoaCreate, PessoaResumo, PessoaResponse, PessoaUpdate


async def create_pessoa(db: AsyncSession, data: PessoaCreate, user_id: int, organizacao_id: int | None = None) -> Pessoa:
    pessoa = Pessoa(**data.model_dump(), criado_por=user_id, organizacao_id=organizacao_id)
    db.add(pessoa)
    await db.flush()
    await db.refresh(pessoa)
    return pessoa


async def get_pessoa(db: AsyncSession, pessoa_id: int) -> Pessoa | None:
    result = await db.execute(select(Pessoa).where(Pessoa.id == pessoa_id))
    return result.scalar_one_or_none()


async def list_pessoas(
    db: AsyncSession,
    user: Usuario,
    page: int = 1,
    per_page: int = 20,
    search: str | None = None,
) -> tuple[list[Pessoa], int]:
    query = select(Pessoa)
    count_query = select(func.count()).select_from(Pessoa)

    query = apply_pessoa_scope(query, user)
    count_query = apply_pessoa_scope(count_query, user)

    if search:
        filter_clause = Pessoa.nome.ilike(f"%{search}%")
        query = query.where(filter_clause)
        count_query = count_query.where(filter_clause)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Pessoa.criado_em.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    items = list(result.scalars().all())

    return items, total


async def update_pessoa(db: AsyncSession, pessoa: Pessoa, data: PessoaUpdate) -> Pessoa:
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(pessoa, key, value)
    await db.flush()
    await db.refresh(pessoa)
    return pessoa


async def delete_pessoa(db: AsyncSession, pessoa: Pessoa) -> None:
    await db.delete(pessoa)
    await db.flush()


async def _count_alertas_ativos(db: AsyncSession, pessoa_id: int) -> int:
    result = await db.execute(
        select(func.count(Alerta.id)).where(
            Alerta.pessoa_id == pessoa_id,
            Alerta.lido.is_(False),
        )
    )
    return int(result.scalar() or 0)


async def get_pessoa_resumo(db: AsyncSession, pessoa_id: int) -> PessoaResumo | None:
    """Build an executive summary for a person's reputation."""
    pessoa = await get_pessoa(db, pessoa_id)
    if not pessoa:
        return None

    sentiment_counts = await db.execute(
        select(Mencao.sentimento, func.count(Mencao.id))
        .where(Mencao.pessoa_id == pessoa_id)
        .group_by(Mencao.sentimento)
    )
    counts = {row[0]: row[1] for row in sentiment_counts.all()}

    positivas = counts.get("positivo", 0)
    negativas = counts.get("negativo", 0)
    neutras = counts.get("neutro", 0)
    mistas = counts.get("misto", 0)
    total = positivas + negativas + neutras + mistas

    tema_result = await db.execute(
        select(Mencao.tema_principal, func.count(Mencao.id).label("cnt"))
        .where(Mencao.pessoa_id == pessoa_id)
        .where(Mencao.tema_principal.isnot(None))
        .group_by(Mencao.tema_principal)
        .order_by(func.count(Mencao.id).desc())
        .limit(1)
    )
    tema_row = tema_result.first()
    tema_dominante = tema_row[0] if tema_row else None

    fonte_result = await db.execute(
        select(Fonte.nome, func.count(Mencao.id).label("cnt"))
        .join(Noticia, Mencao.noticia_id == Noticia.id)
        .join(Fonte, Noticia.fonte_id == Fonte.id)
        .where(Mencao.pessoa_id == pessoa_id)
        .group_by(Fonte.nome)
        .order_by(func.count(Mencao.id).desc())
        .limit(1)
    )
    fonte_row = fonte_result.first()
    fonte_mais_frequente = fonte_row[0] if fonte_row else None

    last_result = await db.execute(
        select(Mencao.criado_em)
        .where(Mencao.pessoa_id == pessoa_id)
        .order_by(Mencao.criado_em.desc())
        .limit(1)
    )
    last_row = last_result.first()
    ultima_mencao = last_row[0] if last_row else None

    score = calculate_ierp(positivas, negativas, neutras, mistas)

    if total == 0:
        risco = "baixo"
    elif negativas > total * 0.4:
        risco = "alto"
    elif negativas > total * 0.2:
        risco = "medio"
    else:
        risco = "baixo"

    alertas_ativos = await _count_alertas_ativos(db, pessoa_id)

    return PessoaResumo(
        pessoa=PessoaResponse.model_validate(pessoa),
        total_mencoes=total,
        mencoes_positivas=positivas,
        mencoes_negativas=negativas,
        mencoes_neutras=neutras,
        mencoes_mistas=mistas,
        score_reputacional=score,
        tema_dominante=tema_dominante,
        fonte_mais_frequente=fonte_mais_frequente,
        ultima_mencao=ultima_mencao,
        alertas_ativos=alertas_ativos,
        risco_geral=risco,
    )


async def list_pessoas_com_resumo(
    db: AsyncSession, user: Usuario, page: int = 1, per_page: int = 20, search: str | None = None
) -> list[PessoaResumo]:
    items, _ = await list_pessoas(db, user, page, per_page, search)
    resumos: list[PessoaResumo] = []
    for pessoa in items:
        resumo = await get_pessoa_resumo(db, pessoa.id)
        if resumo:
            resumos.append(resumo)
    return resumos


def calculate_ierp(positivas: int, negativas: int, neutras: int, mistas: int) -> float:
    total = positivas + negativas + neutras + mistas
    if total == 0:
        return 50.0

    score_raw = (
        (positivas * 1.0)
        + (neutras * 0.5)
        + (mistas * 0.3)
        - (negativas * 1.5)
    )

    max_possible = total * 1.0
    min_possible = total * -1.5

    if max_possible == min_possible:
        return 50.0

    normalized = (score_raw - min_possible) / (max_possible - min_possible) * 100
    return round(max(0.0, min(100.0, normalized)), 1)
