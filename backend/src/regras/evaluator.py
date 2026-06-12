"""Motor de avaliação de regras de alerta configuráveis."""

from datetime import datetime, timedelta

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.mencoes.models import Alerta, Mencao
from src.regras.models import RegraAlerta


async def avaliar_regras_pos_mencao(
    db: AsyncSession,
    pessoa_id: int,
    mencao: Mencao,
    usuario_id: int | None = None,
) -> list[Alerta]:
    """Avalia regras ativas e cria alertas quando condições são atendidas."""
    query = select(RegraAlerta).where(RegraAlerta.ativa.is_(True))
    if usuario_id:
        query = query.where(RegraAlerta.usuario_id == usuario_id)
    query = query.where(
        (RegraAlerta.pessoa_id.is_(None)) | (RegraAlerta.pessoa_id == pessoa_id)
    )
    result = await db.execute(query)
    regras = list(result.scalars().all())

    criados: list[Alerta] = []
    for regra in regras:
        alerta = await _avaliar_regra(db, regra, pessoa_id, mencao)
        if alerta:
            criados.append(alerta)
    return criados


async def _avaliar_regra(
    db: AsyncSession, regra: RegraAlerta, pessoa_id: int, mencao: Mencao
) -> Alerta | None:
    if regra.tipo == "sentimento_negativo":
        if mencao.sentimento != "negativo":
            return None
        titulo = f"Regra: {regra.nome} — menção negativa"
        descricao = regra.descricao or f"Sentimento negativo detectado (regra {regra.nome})"
        severidade = "medio"

    elif regra.tipo == "risco_alto":
        if mencao.risco not in ("alto", "critico"):
            return None
        titulo = f"Regra: {regra.nome} — risco elevado"
        descricao = regra.descricao or f"Risco {mencao.risco} (regra {regra.nome})"
        severidade = "alto"

    elif regra.tipo == "spike":
        limiar = regra.valor or 5
        janela = datetime.utcnow() - timedelta(days=7)
        count_r = await db.execute(
            select(func.count(Mencao.id)).where(
                and_(
                    Mencao.pessoa_id == pessoa_id,
                    Mencao.sentimento == "negativo",
                    Mencao.criado_em >= janela,
                )
            )
        )
        negativas = int(count_r.scalar() or 0)
        if negativas < limiar:
            return None
        titulo = f"Regra: {regra.nome} — pico de negativas"
        descricao = regra.descricao or f"{negativas} menções negativas nos últimos 7 dias"
        severidade = "critico"

    elif regra.tipo == "palavra_chave":
        # Triggers when a specific keyword (stored in regra.condicao) appears in the mention text
        palavra = (regra.condicao or "").strip().lower()
        if not palavra:
            return None
        trecho = (mencao.trecho_relevante or "").lower()
        if palavra not in trecho:
            return None
        titulo = f"Regra: {regra.nome} — palavra-chave '{palavra}' detectada"
        descricao = regra.descricao or f"A palavra-chave '{palavra}' foi encontrada em menção"
        severidade = "medio"

    elif regra.tipo == "tema":
        # Triggers when mention theme matches the configured theme (stored in regra.condicao)
        tema_config = (regra.condicao or "").strip().lower()
        if not tema_config:
            return None
        tema_mencao = (mencao.tema_principal or "").lower()
        if tema_config != tema_mencao:
            return None
        titulo = f"Regra: {regra.nome} — tema '{tema_config}' identificado"
        descricao = regra.descricao or f"Menção classificada no tema '{tema_config}'"
        severidade = "medio"

    elif regra.tipo == "confianca_baixa":
        # Triggers on negative mentions with low identification confidence (possible false positives)
        if mencao.sentimento != "negativo":
            return None
        if mencao.confianca_identificacao != "baixa":
            return None
        titulo = f"Regra: {regra.nome} — menção negativa com confiança baixa"
        descricao = regra.descricao or "Menção negativa com baixa confiança de identificação — requer curadoria manual"
        severidade = "baixo"

    else:
        return None

    dup = await db.execute(
        select(Alerta.id).where(
            and_(
                Alerta.pessoa_id == pessoa_id,
                Alerta.titulo == titulo,
                Alerta.criado_em >= datetime.utcnow() - timedelta(hours=24),
            )
        )
    )
    if dup.scalar_one_or_none():
        return None

    alerta = Alerta(
        pessoa_id=pessoa_id,
        tipo=f"regra:{regra.tipo}",
        titulo=titulo,
        descricao=descricao,
        severidade=severidade,
    )
    db.add(alerta)
    await db.flush()
    return alerta
