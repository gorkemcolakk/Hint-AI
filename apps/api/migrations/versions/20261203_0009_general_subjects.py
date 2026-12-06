"""Matematik dışı dersler: cevap türü, ders alanı ve 'general' soru durumu

Revision ID: 20261203_0009
Revises: 20261121_0008
Create Date: 2026-12-03

"""

import sqlalchemy as sa
from alembic import op

revision = "20261203_0009"
down_revision = "20261121_0008"
branch_labels = None
depends_on = None

OLD_STATUSES = "status IN ('verified','low_confidence','unverifiable','failed')"
NEW_STATUSES = "status IN ('verified','low_confidence','unverifiable','failed','general')"


def upgrade() -> None:
    op.add_column(
        "hidden_solutions",
        sa.Column("answer_type", sa.String(10), nullable=False, server_default="number"),
    )
    op.add_column("hidden_solutions", sa.Column("subject", sa.String(40), nullable=True))
    op.drop_constraint("ck_problems_status", "problems", type_="check")
    op.create_check_constraint("ck_problems_status", "problems", NEW_STATUSES)


def downgrade() -> None:
    # 'general' sorular geri alınırken doğrulanamayan olarak işaretlenir.
    op.execute("UPDATE problems SET status = 'unverifiable' WHERE status = 'general'")
    op.drop_constraint("ck_problems_status", "problems", type_="check")
    op.create_check_constraint("ck_problems_status", "problems", OLD_STATUSES)
    op.drop_column("hidden_solutions", "subject")
    op.drop_column("hidden_solutions", "answer_type")
