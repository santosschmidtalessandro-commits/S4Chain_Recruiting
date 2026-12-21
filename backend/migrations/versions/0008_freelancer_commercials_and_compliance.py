"""freelancer commercials and compliance

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-21 11:08:48.710653
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0008'
down_revision: str | None = '0007'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CHECKS = (
    "status_review",
    "agency_work_review",
    "contract_review",
    "client_approval",
    "privacy_review",
    "evidence_review",
)
ALL_CLEARED = "{" + ", ".join(f'"{c}": true' for c in CHECKS) + "}"


def upgrade() -> None:
    # The single "compliance cleared" flag becomes six separate checks. A cleared proposal keeps counting as cleared.
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.add_column(sa.Column('compliance', sa.JSON(), nullable=False, server_default='{}'))
        batch_op.add_column(sa.Column('intermediary_fee_per_day_eur', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('billing_model', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('hours_per_day', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('payment_terms_days', sa.Integer(), nullable=True))
    proposals = sa.table('proposals', sa.column('compliance', sa.JSON()), sa.column('compliance_cleared', sa.Boolean()))
    op.execute(
        proposals.update().where(proposals.c.compliance_cleared.is_(True)).values(compliance=sa.text(f"'{ALL_CLEARED}'"))
    )
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.drop_column('compliance_cleared')


def downgrade() -> None:
    with op.batch_alter_table('proposals', schema=None) as batch_op:
        batch_op.add_column(sa.Column('compliance_cleared', sa.BOOLEAN(), nullable=True))
        batch_op.drop_column('payment_terms_days')
        batch_op.drop_column('hours_per_day')
        batch_op.drop_column('billing_model')
        batch_op.drop_column('intermediary_fee_per_day_eur')
        batch_op.drop_column('compliance')
