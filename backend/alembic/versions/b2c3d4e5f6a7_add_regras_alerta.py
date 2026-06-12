"""Add regras_alerta table."""

from alembic import op
import sqlalchemy as sa

revision = "b2c3d4e5f6a7"
down_revision = "81ec43efda7c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "regras_alerta",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("pessoa_id", sa.Integer(), nullable=True),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("tipo", sa.String(length=50), nullable=False),
        sa.Column("condicao", sa.String(length=50), nullable=True),
        sa.Column("valor", sa.Integer(), nullable=True),
        sa.Column("ativa", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("criado_em", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["pessoa_id"], ["pessoas.id"]),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuarios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_regras_alerta_usuario_id", "regras_alerta", ["usuario_id"])


def downgrade() -> None:
    op.drop_index("ix_regras_alerta_usuario_id", table_name="regras_alerta")
    op.drop_table("regras_alerta")
