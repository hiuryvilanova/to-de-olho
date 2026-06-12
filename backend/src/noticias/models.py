"""
Radar Reputacional — Noticias Models
"""

from datetime import date, datetime

from sqlalchemy import ARRAY, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base


class Noticia(Base):
    __tablename__ = "noticias"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    fonte_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("fontes.id"))
    autor: Mapped[str | None] = mapped_column(String(255))
    data_publicacao: Mapped[date | None] = mapped_column(Date)
    conteudo_completo: Mapped[str | None] = mapped_column(Text)
    resumo: Mapped[str | None] = mapped_column(Text)
    imagem_url: Mapped[str | None] = mapped_column(Text)
    palavras_chave: Mapped[list[str] | None] = mapped_column(ARRAY(Text), default=list)
    hash_conteudo: Mapped[str | None] = mapped_column(String(64))
    coletado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    coletado_por: Mapped[str | None] = mapped_column(String(50))

    # Relationships
    fonte = relationship("Fonte", lazy="selectin")
    mencoes = relationship("Mencao", back_populates="noticia", lazy="selectin")
