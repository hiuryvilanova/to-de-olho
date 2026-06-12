"""
Radar Reputacional — Fontes Schemas
"""

from datetime import datetime

from pydantic import BaseModel


class FonteCreate(BaseModel):
    nome: str
    url_base: str | None = None
    tipo: str = "jornalistica"
    confiabilidade: str = "media"
    peso: float = 1.0
    cnpj: str | None = None
    tem_autoria: bool = False
    historico_fakenews: bool = False


class FonteUpdate(BaseModel):
    nome: str | None = None
    url_base: str | None = None
    tipo: str | None = None
    confiabilidade: str | None = None
    peso: float | None = None
    tem_autoria: bool | None = None
    historico_fakenews: bool | None = None
    ativa: bool | None = None


class FonteResponse(BaseModel):
    id: int
    nome: str
    url_base: str | None
    tipo: str
    confiabilidade: str
    peso: float
    cnpj: str | None
    tem_autoria: bool
    historico_fakenews: bool
    ativa: bool
    criado_em: datetime

    model_config = {"from_attributes": True}


class FonteListResponse(BaseModel):
    items: list[FonteResponse]
    total: int


class FonteRankingItem(BaseModel):
    fonte_id: int
    nome: str
    confiabilidade: str
    peso_atual: float
    mencoes_total: int
    mencoes_positivas: int
    mencoes_negativas: int
    mencoes_alto_risco: int
    score_dinamico: float
    peso_sugerido: float
