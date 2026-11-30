"""add rate and billing snapshots to quote lines

Revision ID: 7155879b8e3d
Revises: 410ecd9b65a3
Create Date: 2026-11-26 21:48:45.365835

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7155879b8e3d'
down_revision: Union[str, Sequence[str], None] = '410ecd9b65a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
