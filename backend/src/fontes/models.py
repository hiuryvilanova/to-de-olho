"""
Radar Reputacional — Fontes Models
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Fonte(Base):
    __tablename__ = "fontes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url_base: Mapped[str | None] = mapped_column(Text)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    # oficial, jornalistica, blog, rede_social, portal_transparencia
    confiabilidade: Mapped[str] = mapped_column(String(50), nullable=False)
    # oficial, alta, media, baixa, risco
    peso: Mapped[float] = mapped_column(Numeric(3, 1), default=1.0)
    cnpj: Mapped[str | None] = mapped_column(String(18))
    tem_autoria: Mapped[bool] = mapped_column(Boolean, default=False)
    historico_fakenews: Mapped[bool] = mapped_column(Boolean, default=False)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
