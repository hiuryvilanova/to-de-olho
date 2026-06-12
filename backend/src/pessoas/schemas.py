"""
Radar Reputacional — Pessoas Schemas
"""

from datetime import datetime

from pydantic import BaseModel


class PessoaCreate(BaseModel):
    nome: str
    apelidos: list[str] = []
    cidade: str | None = None
    estado: str | None = None
    cargo: str | None = None
    empresa: str | None = None
    partido: str | None = None
    palavras_chave: list[str] = []
    observacoes: str | None = None
    foto_url: str | None = None
    twitter_handle: str | None = None
    instagram_handle: str | None = None
    youtube_handle: str | None = None


class PessoaUpdate(BaseModel):
    nome: str | None = None
    apelidos: list[str] | None = None
    cidade: str | None = None
    estado: str | None = None
    cargo: str | None = None
    empresa: str | None = None
    partido: str | None = None
    palavras_chave: list[str] | None = None
    observacoes: str | None = None
    foto_url: str | None = None
    twitter_handle: str | None = None
    instagram_handle: str | None = None
    youtube_handle: str | None = None


class PessoaResponse(BaseModel):
    id: int
    nome: str
    apelidos: list[str]
    cidade: str | None
    estado: str | None
    cargo: str | None
    empresa: str | None
    partido: str | None
    palavras_chave: list[str]
    observacoes: str | None
    foto_url: str | None
    twitter_handle: str | None = None
    instagram_handle: str | None = None
    youtube_handle: str | None = None
    criado_em: datetime
    atualizado_em: datetime

    model_config = {"from_attributes": True}


class PessoaResumo(BaseModel):
    """Executive summary for a person's reputation dashboard."""
    pessoa: PessoaResponse
    total_mencoes: int = 0
    mencoes_positivas: int = 0
    mencoes_negativas: int = 0
    mencoes_neutras: int = 0
    mencoes_mistas: int = 0
    score_reputacional: float = 50.0
    tema_dominante: str | None = None
    fonte_mais_frequente: str | None = None
    ultima_mencao: datetime | None = None
    alertas_ativos: int = 0
    risco_geral: str = "baixo"


class PessoaListResponse(BaseModel):
    items: list[PessoaResponse]
    total: int
    page: int
    per_page: int
