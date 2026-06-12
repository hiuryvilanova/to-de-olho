from datetime import datetime

from pydantic import BaseModel, Field


class RegraAlertaCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    pessoa_id: int | None = None
    tipo: str = Field(pattern="^(sentimento_negativo|risco_alto|spike_negativo)$")
    condicao: str = Field(default="gte", pattern="^(gte|eq)$")
    valor: int = Field(default=1, ge=1, le=100)
    descricao: str | None = None
    ativa: bool = True


class RegraAlertaUpdate(BaseModel):
    nome: str | None = None
    pessoa_id: int | None = None
    tipo: str | None = None
    condicao: str | None = None
    valor: int | None = None
    descricao: str | None = None
    ativa: bool | None = None


class RegraAlertaResponse(BaseModel):
    id: int
    usuario_id: int
    pessoa_id: int | None
    nome: str
    tipo: str
    condicao: str | None
    valor: int | None
    ativa: bool
    descricao: str | None
    criado_em: datetime

    model_config = {"from_attributes": True}
