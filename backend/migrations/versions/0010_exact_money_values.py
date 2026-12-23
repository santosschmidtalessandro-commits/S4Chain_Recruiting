"""exact money values and the no-bid status

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-23 11:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0010'
down_revision: str | None = '0009'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


MONEY_COLUMNS = {
    'tenders': ('value_eur',),
    'tender_assessments': ('revenue_potential_eur',),
    'freelancers': ('day_rate_eur',),
    'staffing_requests': ('client_day_rate_eur', 'max_day_rate_eur'),
    'proposals': ('contractor_day_rate_eur', 'expenses_per_day_eur', 'intermediary_fee_per_day_eur'),
}


def upgrade() -> None:
    # Amounts are rounded to whole cents first, then stored as NUMERIC(12, 2). The "No bid" status needs no change:
    # statuses are stored as text and checked by the application.
    for table, columns in MONEY_COLUMNS.items():
        for column in columns:
            op.execute(f'UPDATE {table} SET {column} = ROUND({column}, 2) WHERE {column} IS NOT NULL')
        with op.batch_alter_table(table, schema=None) as batch_op:
            for column in columns:
                batch_op.alter_column(column, existing_type=sa.Float(), type_=sa.Numeric(12, 2), existing_nullable=True)


def downgrade() -> None:
    op.execute("UPDATE tender_assessments SET status = 'Lost' WHERE status = 'No bid'")
    for table, columns in MONEY_COLUMNS.items():
        with op.batch_alter_table(table, schema=None) as batch_op:
            for column in columns:
                batch_op.alter_column(column, existing_type=sa.Numeric(12, 2), type_=sa.Float(), existing_nullable=True)
