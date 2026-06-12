"""
Radar Reputacional — Auth Schemas
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegistroRequest(BaseModel):
    nome: str = Field(min_length=2, max_length=255)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: "UsuarioResponse"


class UsuarioResponse(BaseModel):
    id: int
    nome: str
    email: str
    papel: str
    ativo: bool
    organizacao_id: int | None = None
    criado_em: datetime
    ultimo_acesso: datetime | None = None

    model_config = {"from_attributes": True}


class UsuarioUpdate(BaseModel):
    nome: str | None = None
    email: EmailStr | None = None
    senha_atual: str | None = None
    senha_nova: str | None = None


class EsqueciSenhaRequest(BaseModel):
    email: EmailStr


class RedefinirSenhaRequest(BaseModel):
    token: str = Field(min_length=20)
    senha_nova: str = Field(min_length=8, max_length=128)


class EsqueciSenhaResponse(BaseModel):
    message: str
    dev_token: str | None = None
