"""add business section to quote lines

Revision ID: b7e312d88f01
Revises: 36c4d870aa9a
Create Date: 2026-12-04

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e312d88f01"
down_revision: Union[str, Sequence[str], None] = "36c4d870aa9a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "quote_lines",
        sa.Column("business_section_id", sa.Integer(), nullable=True),
    )
    op.create_index(
        op.f("ix_quote_lines_business_section_id"),
        "quote_lines",
        ["business_section_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f(
            "fk_quote_lines_business_section_id_business_sections"
        ),
        "quote_lines",
        "business_sections",
        ["business_section_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_quote_lines_business_section_id_business_sections"),
        "quote_lines",
        type_="foreignkey",
    )
    op.drop_index(
        op.f("ix_quote_lines_business_section_id"),
        table_name="quote_lines",
    )
    op.drop_column("quote_lines", "business_section_id")
