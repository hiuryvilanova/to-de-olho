"""
Radar Reputacional — Mencoes Models
"""

from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Mencao(Base):
    __tablename__ = "mencoes"
    __table_args__ = (UniqueConstraint("pessoa_id", "noticia_id", name="uq_pessoa_noticia"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int] = mapped_column(Integer, ForeignKey("pessoas.id", ondelete="CASCADE"), index=True)
    noticia_id: Mapped[int] = mapped_column(Integer, ForeignKey("noticias.id", ondelete="CASCADE"))
    sentimento: Mapped[str | None] = mapped_column(String(20))
    sentimento_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    tema_principal: Mapped[str | None] = mapped_column(String(100))
    temas_secundarios: Mapped[list[str] | None] = mapped_column(ARRAY(Text), default=list)
    risco: Mapped[str | None] = mapped_column(String(20))
    confianca_identificacao: Mapped[str | None] = mapped_column(String(20))
    trecho_relevante: Mapped[str | None] = mapped_column(Text)
    palavras_criticas: Mapped[list[str] | None] = mapped_column(ARRAY(Text), default=list)
    validada: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=None)
    validada_por: Mapped[int | None] = mapped_column(Integer, ForeignKey("usuarios.id"), nullable=True)
    validada_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationships
    pessoa = relationship("Pessoa", back_populates="mencoes")
    noticia = relationship("Noticia", back_populates="mencoes")


class Alerta(Base):
    __tablename__ = "alertas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int] = mapped_column(Integer, ForeignKey("pessoas.id", ondelete="CASCADE"), index=True)
    tipo: Mapped[str | None] = mapped_column(String(50))
    titulo: Mapped[str] = mapped_column(Text, nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    severidade: Mapped[str | None] = mapped_column(String(20))
    mencao_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("mencoes.id"))
    lido: Mapped[bool] = mapped_column(default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Relationships
    pessoa = relationship("Pessoa", back_populates="alertas")
    mencao = relationship("Mencao", lazy="selectin")
