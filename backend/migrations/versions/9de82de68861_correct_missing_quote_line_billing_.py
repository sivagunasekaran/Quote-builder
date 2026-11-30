"""correct missing quote line billing columns

Revision ID: 9de82de68861
Revises: 211c72d110cb
Create Date: 2026-11-26 22:03:18.265368

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9de82de68861'
down_revision: Union[str, Sequence[str], None] = '211c72d110cb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("quote_lines")
    }

    if "bill_rate" not in existing_columns:
        op.add_column(
            "quote_lines",
            sa.Column(
                "bill_rate",
                sa.Numeric(12, 4),
                nullable=True,
            ),
        )

    if "billing_amount" not in existing_columns:
        op.add_column(
            "quote_lines",
            sa.Column(
                "billing_amount",
                sa.Numeric(14, 2),
                nullable=True,
            ),
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("quote_lines")
    }

    if "billing_amount" in existing_columns:
        op.drop_column("quote_lines", "billing_amount")

    if "bill_rate" in existing_columns:
        op.drop_column("quote_lines", "bill_rate")