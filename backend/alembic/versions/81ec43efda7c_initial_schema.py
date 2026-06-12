"""initial schema

Revision ID: 81ec43efda7c
Revises: 
Create Date: 2026-06-11 20:32:59.591030

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '81ec43efda7c'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("papel", sa.String(length=50), nullable=False, server_default="analista"),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("ultimo_acesso", sa.DateTime(), nullable=True),
    )
    op.create_unique_constraint("uq_usuarios_email", "usuarios", ["email"])

    op.create_table(
        "pessoas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nome", sa.String(length=500), nullable=False),
        sa.Column("apelidos", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("cidade", sa.String(length=255), nullable=True),
        sa.Column("estado", sa.String(length=2), nullable=True),
        sa.Column("cargo", sa.String(length=255), nullable=True),
        sa.Column("empresa", sa.String(length=255), nullable=True),
        sa.Column("partido", sa.String(length=100), nullable=True),
        sa.Column("palavras_chave", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("observacoes", sa.Text(), nullable=True),
        sa.Column("foto_url", sa.Text(), nullable=True),
        sa.Column("criado_por", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("atualizado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "fontes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.Column("url_base", sa.Text(), nullable=True),
        sa.Column("tipo", sa.String(length=50), nullable=False),
        sa.Column("confiabilidade", sa.String(length=50), nullable=False),
        sa.Column("peso", sa.Numeric(3, 1), nullable=False, server_default="1.0"),
        sa.Column("cnpj", sa.String(length=18), nullable=True),
        sa.Column("tem_autoria", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "historico_fakenews", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "noticias",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("fonte_id", sa.Integer(), sa.ForeignKey("fontes.id"), nullable=True),
        sa.Column("autor", sa.String(length=255), nullable=True),
        sa.Column("data_publicacao", sa.Date(), nullable=True),
        sa.Column("conteudo_completo", sa.Text(), nullable=True),
        sa.Column("resumo", sa.Text(), nullable=True),
        sa.Column("imagem_url", sa.Text(), nullable=True),
        sa.Column("palavras_chave", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("hash_conteudo", sa.String(length=64), nullable=True),
        sa.Column("coletado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("coletado_por", sa.String(length=50), nullable=True),
    )
    op.create_unique_constraint("uq_noticias_url", "noticias", ["url"])

    op.create_table(
        "mencoes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pessoa_id", sa.Integer(), sa.ForeignKey("pessoas.id", ondelete="CASCADE"), nullable=False),
        sa.Column("noticia_id", sa.Integer(), sa.ForeignKey("noticias.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sentimento", sa.String(length=20), nullable=True),
        sa.Column("sentimento_score", sa.Numeric(4, 3), nullable=True),
        sa.Column("tema_principal", sa.String(length=100), nullable=True),
        sa.Column("temas_secundarios", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("risco", sa.String(length=20), nullable=True),
        sa.Column("confianca_identificacao", sa.String(length=20), nullable=True),
        sa.Column("trecho_relevante", sa.Text(), nullable=True),
        sa.Column("palavras_criticas", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )
    op.create_unique_constraint("uq_pessoa_noticia", "mencoes", ["pessoa_id", "noticia_id"])

    op.create_table(
        "alertas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pessoa_id", sa.Integer(), sa.ForeignKey("pessoas.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo", sa.String(length=50), nullable=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("severidade", sa.String(length=20), nullable=True),
        sa.Column("mencao_id", sa.Integer(), sa.ForeignKey("mencoes.id"), nullable=True),
        sa.Column("lido", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "logs_auditoria",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("acao", sa.String(length=100), nullable=False),
        sa.Column("detalhes", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    op.create_table(
        "tarefas_coleta",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pessoa_id", sa.Integer(), sa.ForeignKey("pessoas.id"), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pendente"),
        sa.Column("tipo", sa.String(length=50), nullable=True),
        sa.Column("noticias_encontradas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("noticias_novas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("erro", sa.Text(), nullable=True),
        sa.Column("iniciado_em", sa.DateTime(), nullable=True),
        sa.Column("concluido_em", sa.DateTime(), nullable=True),
        sa.Column("criado_em", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
    )

    op.create_index("idx_usuarios_email", "usuarios", ["email"])
    op.create_index("idx_pessoas_nome", "pessoas", ["nome"])
    op.create_index("idx_fontes_nome", "fontes", ["nome"])
    op.create_index("idx_noticias_url", "noticias", ["url"])
    op.create_index("idx_noticias_data", "noticias", ["data_publicacao"])
    op.create_index("idx_noticias_fonte", "noticias", ["fonte_id"])
    op.create_index("idx_mencoes_pessoa", "mencoes", ["pessoa_id"])
    op.create_index("idx_mencoes_sentimento", "mencoes", ["sentimento"])
    op.create_index("idx_mencoes_tema", "mencoes", ["tema_principal"])
    op.create_index("idx_alertas_pessoa", "alertas", ["pessoa_id"])
    op.create_index("idx_alertas_lido", "alertas", ["lido"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("idx_alertas_lido", table_name="alertas")
    op.drop_index("idx_alertas_pessoa", table_name="alertas")
    op.drop_index("idx_mencoes_tema", table_name="mencoes")
    op.drop_index("idx_mencoes_sentimento", table_name="mencoes")
    op.drop_index("idx_mencoes_pessoa", table_name="mencoes")
    op.drop_index("idx_noticias_fonte", table_name="noticias")
    op.drop_index("idx_noticias_data", table_name="noticias")
    op.drop_index("idx_noticias_url", table_name="noticias")
    op.drop_index("idx_fontes_nome", table_name="fontes")
    op.drop_index("idx_pessoas_nome", table_name="pessoas")
    op.drop_index("idx_usuarios_email", table_name="usuarios")

    op.drop_table("tarefas_coleta")
    op.drop_table("logs_auditoria")
    op.drop_table("alertas")
    op.drop_constraint("uq_pessoa_noticia", "mencoes", type_="unique")
    op.drop_table("mencoes")
    op.drop_constraint("uq_noticias_url", "noticias", type_="unique")
    op.drop_table("noticias")
    op.drop_table("fontes")
    op.drop_table("pessoas")
    op.drop_constraint("uq_usuarios_email", "usuarios", type_="unique")
    op.drop_table("usuarios")
