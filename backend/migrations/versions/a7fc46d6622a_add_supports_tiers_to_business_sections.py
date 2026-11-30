"""add supports tiers to business sections

Revision ID: a7fc46d6622a
Revises: 0f080b70078e
Create Date: 2026-11-25 18:51:31.993434

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7fc46d6622a'
down_revision: Union[str, Sequence[str], None] = '0f080b70078e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "business_sections",
        sa.Column(
            "supports_tiers",
            sa.Boolean(),
            server_default="1",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("business_sections", "supports_tiers")