from pydantic import BaseModel, Field


class OrganizacaoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")


class OrganizacaoResponse(BaseModel):
    id: int
    nome: str
    slug: str
    plano: str
    ativa: bool

    model_config = {"from_attributes": True}
