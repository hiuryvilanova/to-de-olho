"""Curadoria humana de menções."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.mencoes.models import Mencao
from src.noticias.models import Noticia
from src.fontes.models import Fonte


async def list_mencoes_pendentes(
    db: AsyncSession, pessoa_ids: list[int] | None, page: int = 1, per_page: int = 20
) -> tuple[list[dict], int]:
    from sqlalchemy import func

    base = (
        select(Mencao)
        .where(Mencao.validada.is_(None))
        .order_by(Mencao.criado_em.desc())
    )
    count_q = select(func.count()).select_from(Mencao).where(Mencao.validada.is_(None))

    if pessoa_ids is not None:
        if not pessoa_ids:
            return [], 0
        base = base.where(Mencao.pessoa_id.in_(pessoa_ids))
        count_q = count_q.where(Mencao.pessoa_id.in_(pessoa_ids))

    total = (await db.execute(count_q)).scalar() or 0
    result = await db.execute(base.offset((page - 1) * per_page).limit(per_page))
    mencoes = list(result.scalars().all())

    items = []
    for m in mencoes:
        noticia_r = await db.execute(
            select(Noticia.titulo, Noticia.url, Fonte.nome)
            .outerjoin(Fonte, Noticia.fonte_id == Fonte.id)
            .where(Noticia.id == m.noticia_id)
        )
        row = noticia_r.first()
        items.append({
            "id": m.id,
            "pessoa_id": m.pessoa_id,
            "sentimento": m.sentimento,
            "tema_principal": m.tema_principal,
            "risco": m.risco,
            "confianca_identificacao": m.confianca_identificacao,
            "trecho_relevante": m.trecho_relevante,
            "criado_em": m.criado_em,
            "noticia_titulo": row[0] if row else None,
            "noticia_url": row[1] if row else None,
            "fonte_nome": row[2] if row else None,
        })
    return items, total


async def validar_mencao(
    db: AsyncSession, mencao_id: int, validada: bool, usuario_id: int
) -> Mencao | None:
    result = await db.execute(select(Mencao).where(Mencao.id == mencao_id))
    mencao = result.scalar_one_or_none()
    if not mencao:
        return None
    mencao.validada = validada
    mencao.validada_por = usuario_id
    mencao.validada_em = datetime.utcnow()
    await db.flush()
    return mencao
