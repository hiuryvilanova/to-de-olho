"""
Radar Reputacional — Noticias Schemas
"""

from datetime import date, datetime

from pydantic import BaseModel


class NoticiaResponse(BaseModel):
    id: int
    titulo: str
    url: str
    fonte_id: int | None
    fonte_nome: str | None = None
    fonte_confiabilidade: str | None = None
    autor: str | None
    data_publicacao: date | None
    resumo: str | None
    imagem_url: str | None
    palavras_chave: list[str]
    coletado_em: datetime
    coletado_por: str | None
    sentimento: str | None = None
    risco: str | None = None
    tema_principal: str | None = None
    trecho_relevante: str | None = None

    model_config = {"from_attributes": True}


class NoticiaListResponse(BaseModel):
    items: list[NoticiaResponse]
    total: int
    page: int
    per_page: int
