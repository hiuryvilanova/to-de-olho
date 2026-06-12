"""
Radar Reputacional — Fontes Service
"""

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.fontes.models import Fonte
from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.fontes.schemas import FonteCreate, FonteUpdate


async def create_fonte(db: AsyncSession, data: FonteCreate) -> Fonte:
    fonte = Fonte(**data.model_dump())
    db.add(fonte)
    await db.flush()
    await db.refresh(fonte)
    return fonte


async def get_fonte(db: AsyncSession, fonte_id: int) -> Fonte | None:
    result = await db.execute(select(Fonte).where(Fonte.id == fonte_id))
    return result.scalar_one_or_none()


async def get_fonte_by_name(db: AsyncSession, nome: str) -> Fonte | None:
    result = await db.execute(select(Fonte).where(Fonte.nome.ilike(nome)))
    return result.scalar_one_or_none()


async def get_or_create_fonte(db: AsyncSession, nome: str, url: str = "") -> Fonte:
    """Get existing source or create a new one with default settings."""
    fonte = await get_fonte_by_name(db, nome)
    if fonte:
        return fonte
    return await create_fonte(db, FonteCreate(nome=nome, url_base=url))


async def list_fontes(db: AsyncSession) -> tuple[list[Fonte], int]:
    count_result = await db.execute(select(func.count()).select_from(Fonte))
    total = count_result.scalar() or 0
    result = await db.execute(select(Fonte).order_by(Fonte.nome))
    items = list(result.scalars().all())
    return items, total


async def update_fonte(db: AsyncSession, fonte: Fonte, data: FonteUpdate) -> Fonte:
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(fonte, key, value)
    await db.flush()
    await db.refresh(fonte)
    return fonte


async def seed_fontes(db: AsyncSession) -> int:
    """Seed the database with known Brazilian news sources."""
    fontes_seed = [
        # Fontes oficiais
        {"nome": "Diário Oficial da União", "url_base": "https://www.in.gov.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "TSE", "url_base": "https://www.tse.jus.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "TCU", "url_base": "https://portal.tcu.gov.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "CGU", "url_base": "https://www.gov.br/cgu", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "Câmara dos Deputados", "url_base": "https://www.camara.leg.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "Senado Federal", "url_base": "https://www.senado.leg.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "Supremo Tribunal Federal", "url_base": "https://portal.stf.jus.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 2.0, "tem_autoria": True},
        {"nome": "Agência Brasil", "url_base": "https://agenciabrasil.ebc.com.br", "tipo": "oficial", "confiabilidade": "oficial", "peso": 1.8, "tem_autoria": True},
        # Fontes jornalísticas — alta confiabilidade
        {"nome": "G1", "url_base": "https://g1.globo.com", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "Folha de S.Paulo", "url_base": "https://www.folha.uol.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "O Estadão", "url_base": "https://www.estadao.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "UOL", "url_base": "https://www.uol.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "CNN Brasil", "url_base": "https://www.cnnbrasil.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "Metrópoles", "url_base": "https://www.metropoles.com", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "Poder360", "url_base": "https://www.poder360.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "Correio Braziliense", "url_base": "https://www.correiobraziliense.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.3, "tem_autoria": True},
        {"nome": "Valor Econômico", "url_base": "https://valor.globo.com", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.5, "tem_autoria": True},
        {"nome": "Revista Veja", "url_base": "https://veja.abril.com.br", "tipo": "jornalistica", "confiabilidade": "alta", "peso": 1.3, "tem_autoria": True},
        # Fontes jornalísticas — média confiabilidade
        {"nome": "R7", "url_base": "https://www.r7.com", "tipo": "jornalistica", "confiabilidade": "media", "peso": 1.0, "tem_autoria": True},
        {"nome": "Terra", "url_base": "https://www.terra.com.br", "tipo": "jornalistica", "confiabilidade": "media", "peso": 1.0, "tem_autoria": True},
        {"nome": "iG", "url_base": "https://ig.com.br", "tipo": "jornalistica", "confiabilidade": "media", "peso": 1.0, "tem_autoria": True},
    ]

    created = 0
    for fonte_data in fontes_seed:
        existing = await get_fonte_by_name(db, fonte_data["nome"])
        if not existing:
            fonte = Fonte(**fonte_data)
            db.add(fonte)
            created += 1

    await db.flush()
    return created


def _calcular_score_fonte(
    peso: float,
    total: int,
    positivas: int,
    negativas: int,
    alto_risco: int,
) -> float:
    if total == 0:
        return round(max(0.0, min(100.0, peso * 40)), 2)
    bruto = (peso * 20) + (positivas * 2.0) - (negativas * 3.0) - (alto_risco * 4.0)
    normalizado = max(0.0, min(100.0, (bruto / max(1, total)) * 10))
    return round(normalizado, 2)


def _sugerir_peso(score: float) -> float:
    if score >= 75:
        return 2.0
    if score >= 55:
        return 1.5
    if score >= 35:
        return 1.0
    return 0.7


async def get_fontes_ranking_dinamico(db: AsyncSession) -> list[dict]:
    query = await db.execute(
        select(
            Fonte.id,
            Fonte.nome,
            Fonte.confiabilidade,
            Fonte.peso,
            func.count(Mencao.id).label("total"),
            func.sum(case((Mencao.sentimento == "positivo", 1), else_=0)).label("positivas"),
            func.sum(case((Mencao.sentimento == "negativo", 1), else_=0)).label("negativas"),
            func.sum(case((Mencao.risco == "alto", 1), else_=0)).label("alto_risco"),
        )
        .outerjoin(Noticia, Noticia.fonte_id == Fonte.id)
        .outerjoin(Mencao, Mencao.noticia_id == Noticia.id)
        .group_by(Fonte.id, Fonte.nome, Fonte.confiabilidade, Fonte.peso)
        .order_by(Fonte.nome)
    )

    items = []
    for row in query.all():
        total = int(row.total or 0)
        positivas = int(row.positivas or 0)
        negativas = int(row.negativas or 0)
        alto_risco = int(row.alto_risco or 0)
        peso = float(row.peso or 1.0)

        score = _calcular_score_fonte(
            peso=peso,
            total=total,
            positivas=positivas,
            negativas=negativas,
            alto_risco=alto_risco,
        )

        items.append(
            {
                "fonte_id": row.id,
                "nome": row.nome,
                "confiabilidade": row.confiabilidade,
                "peso_atual": peso,
                "mencoes_total": total,
                "mencoes_positivas": positivas,
                "mencoes_negativas": negativas,
                "mencoes_alto_risco": alto_risco,
                "score_dinamico": score,
                "peso_sugerido": _sugerir_peso(score),
            }
        )

    return sorted(items, key=lambda x: x["score_dinamico"], reverse=True)


async def aplicar_pesos_sugeridos(db: AsyncSession) -> dict:
    ranking = await get_fontes_ranking_dinamico(db)
    atualizadas = 0
    for item in ranking:
        if item["peso_atual"] == item["peso_sugerido"]:
            continue
        fonte_result = await db.execute(select(Fonte).where(Fonte.id == item["fonte_id"]))
        fonte = fonte_result.scalar_one_or_none()
        if fonte is None:
            continue
        fonte.peso = item["peso_sugerido"]
        atualizadas += 1

    await db.flush()
    return {"fontes_avaliadas": len(ranking), "fontes_atualizadas": atualizadas}
