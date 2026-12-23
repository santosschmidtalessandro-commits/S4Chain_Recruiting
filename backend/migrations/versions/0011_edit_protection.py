"""edit protection: a version number on every editable record

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-23 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0011'
down_revision: str | None = '0010'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


TABLES = (
    'tenders',
    'tender_assessments',
    'freelancers',
    'staffing_requests',
    'proposals',
    'jobs',
    'candidates',
    'applications',
)


def upgrade() -> None:
    # Existing records start at version 1.
    for table in TABLES:
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.add_column(sa.Column('version', sa.Integer(), server_default='1', nullable=False))


def downgrade() -> None:
    for table in TABLES:
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.drop_column('version')
