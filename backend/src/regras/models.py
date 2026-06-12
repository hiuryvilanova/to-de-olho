"""Regras de alerta configuráveis."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class RegraAlerta(Base):
    __tablename__ = "regras_alerta"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"), index=True)
    pessoa_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("pessoas.id"), nullable=True)
    nome: Mapped[str] = mapped_column(String(120))
    tipo: Mapped[str] = mapped_column(String(50))  # sentimento_negativo, risco_alto, spike
    condicao: Mapped[str | None] = mapped_column(String(50))  # gte, eq
    valor: Mapped[int | None] = mapped_column(Integer)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    descricao: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
