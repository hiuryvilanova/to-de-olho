"""
Radar Reputacional — Mencoes Schemas
"""

from datetime import datetime

from pydantic import BaseModel


class MencaoResponse(BaseModel):
    id: int
    pessoa_id: int
    noticia_id: int
    sentimento: str | None
    sentimento_score: float | None
    tema_principal: str | None
    temas_secundarios: list[str]
    risco: str | None
    confianca_identificacao: str | None
    trecho_relevante: str | None
    palavras_criticas: list[str]
    criado_em: datetime
    # Flattened noticia fields
    noticia_titulo: str | None = None
    noticia_url: str | None = None
    noticia_data: str | None = None
    fonte_nome: str | None = None
    fonte_confiabilidade: str | None = None

    model_config = {"from_attributes": True}


class MencaoListResponse(BaseModel):
    items: list[MencaoResponse]
    total: int
    page: int
    per_page: int


class TimelineItem(BaseModel):
    mes: str  # "2026-01"
    positivas: int = 0
    negativas: int = 0
    neutras: int = 0
    mistas: int = 0
    total: int = 0


class TimelineResponse(BaseModel):
    items: list[TimelineItem]


class TemaDistribuicao(BaseModel):
    tema: str
    count: int
    percentual: float


class FonteDistribuicao(BaseModel):
    fonte: str
    confiabilidade: str
    count: int


class AlertaResponse(BaseModel):
    id: int
    pessoa_id: int
    tipo: str | None
    titulo: str
    descricao: str | None
    severidade: str | None
    lido: bool
    criado_em: datetime

    model_config = {"from_attributes": True}


class AlertaListResponse(BaseModel):
    items: list[AlertaResponse]
    total: int
    page: int = 1
    per_page: int = 50
