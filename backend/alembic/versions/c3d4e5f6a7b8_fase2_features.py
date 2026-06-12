"""Fase 2: organizações, curadoria, redes sociais, geo."""

from alembic import op
import sqlalchemy as sa

revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizacoes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("plano", sa.String(length=50), server_default="basico"),
        sa.Column("ativa", sa.Boolean(), server_default="true"),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_organizacoes_slug", "organizacoes", ["slug"])

    op.add_column("usuarios", sa.Column("organizacao_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_usuarios_organizacao", "usuarios", "organizacoes", ["organizacao_id"], ["id"])
    op.create_index("ix_usuarios_organizacao_id", "usuarios", ["organizacao_id"])

    op.add_column("pessoas", sa.Column("twitter_handle", sa.String(length=100), nullable=True))
    op.add_column("pessoas", sa.Column("instagram_handle", sa.String(length=100), nullable=True))
    op.add_column("pessoas", sa.Column("youtube_handle", sa.String(length=100), nullable=True))
    op.add_column("pessoas", sa.Column("organizacao_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_pessoas_organizacao", "pessoas", "organizacoes", ["organizacao_id"], ["id"])
    op.create_index("ix_pessoas_organizacao_id", "pessoas", ["organizacao_id"])

    op.add_column("mencoes", sa.Column("validada", sa.Boolean(), nullable=True))
    op.add_column("mencoes", sa.Column("validada_por", sa.Integer(), nullable=True))
    op.add_column("mencoes", sa.Column("validada_em", sa.DateTime(), nullable=True))
    op.create_foreign_key("fk_mencoes_validada_por", "mencoes", "usuarios", ["validada_por"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_mencoes_validada_por", "mencoes", type_="foreignkey")
    op.drop_column("mencoes", "validada_em")
    op.drop_column("mencoes", "validada_por")
    op.drop_column("mencoes", "validada")
    op.drop_constraint("fk_pessoas_organizacao", "pessoas", type_="foreignkey")
    op.drop_index("ix_pessoas_organizacao_id", "pessoas")
    op.drop_column("pessoas", "organizacao_id")
    op.drop_column("pessoas", "youtube_handle")
    op.drop_column("pessoas", "instagram_handle")
    op.drop_column("pessoas", "twitter_handle")
    op.drop_constraint("fk_usuarios_organizacao", "usuarios", type_="foreignkey")
    op.drop_index("ix_usuarios_organizacao_id", "usuarios")
    op.drop_column("usuarios", "organizacao_id")
    op.drop_index("ix_organizacoes_slug", "organizacoes")
    op.drop_table("organizacoes")
