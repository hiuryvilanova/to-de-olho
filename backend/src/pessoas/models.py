"""
Radar Reputacional — Pessoas Models
"""

from datetime import datetime

from sqlalchemy import ARRAY, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Pessoa(Base):
    __tablename__ = "pessoas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    apelidos: Mapped[list[str] | None] = mapped_column(ARRAY(Text), default=list)
    cidade: Mapped[str | None] = mapped_column(String(255))
    estado: Mapped[str | None] = mapped_column(String(2))
    cargo: Mapped[str | None] = mapped_column(String(255))
    empresa: Mapped[str | None] = mapped_column(String(255))
    partido: Mapped[str | None] = mapped_column(String(100))
    palavras_chave: Mapped[list[str] | None] = mapped_column(ARRAY(Text), default=list)
    observacoes: Mapped[str | None] = mapped_column(Text)
    foto_url: Mapped[str | None] = mapped_column(Text)
    twitter_handle: Mapped[str | None] = mapped_column(String(100))
    instagram_handle: Mapped[str | None] = mapped_column(String(100))
    youtube_handle: Mapped[str | None] = mapped_column(String(100))
    criado_por: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuarios.id"))
    organizacao_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("organizacoes.id"), nullable=True, index=True
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    mencoes = relationship("Mencao", back_populates="pessoa", lazy="selectin")
    alertas = relationship("Alerta", back_populates="pessoa", lazy="selectin")
