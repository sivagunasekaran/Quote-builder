"""add business section to quote lines

Revision ID: 0f080b70078e
Revises: 42f147ea6b54
Create Date: 2026-11-24 20:12:10.453637

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0f080b70078e'
down_revision: Union[str, Sequence[str], None] = '42f147ea6b54'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "quote_lines",
        sa.Column("bill_rate", sa.Numeric(12, 4), nullable=True),
    )
    op.add_column(
        "quote_lines",
        sa.Column("billing_amount", sa.Numeric(14, 2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("quote_lines", "billing_amount")
    op.drop_column("quote_lines", "bill_rate")