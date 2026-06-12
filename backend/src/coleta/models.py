"""
Radar Reputacional — Coleta Models
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class TarefaColeta(Base):
    __tablename__ = "tarefas_coleta"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pessoa_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("pessoas.id"))
    status: Mapped[str] = mapped_column(String(50), default="pendente")
    tipo: Mapped[str | None] = mapped_column(String(50))
    noticias_encontradas: Mapped[int] = mapped_column(Integer, default=0)
    noticias_novas: Mapped[int] = mapped_column(Integer, default=0)
    erro: Mapped[str | None] = mapped_column(Text)
    iniciado_em: Mapped[datetime | None] = mapped_column(DateTime)
    concluido_em: Mapped[datetime | None] = mapped_column(DateTime)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
