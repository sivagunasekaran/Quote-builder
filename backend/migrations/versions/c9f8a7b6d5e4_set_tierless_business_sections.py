"""mark non-tiered business sections

Revision ID: c9f8a7b6d5e4
Revises: b7e312d88f01
Create Date: 2026-12-04

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c9f8a7b6d5e4"
down_revision: Union[str, Sequence[str], None] = "b7e312d88f01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    business_sections = sa.table(
        "business_sections",
        sa.column("section_name", sa.String()),
        sa.column("supports_tiers", sa.Boolean()),
    )
    op.get_bind().execute(
        business_sections.update()
        .where(
            business_sections.c.section_name.in_(
                [
                    "Application Delivery",
                    "Systems Integration Delivery",
                    "Management Consulting",
                ]
            )
        )
        .values(
            supports_tiers=sa.case(
                (
                    business_sections.c.section_name
                    == "Application Delivery",
                    True,
                ),
                else_=False,
            )
        )
    )


def downgrade() -> None:
    business_sections = sa.table(
        "business_sections",
        sa.column("section_name", sa.String()),
        sa.column("supports_tiers", sa.Boolean()),
    )
    op.get_bind().execute(
        business_sections.update()
        .where(
            business_sections.c.section_name.in_(
                [
                    "Application Delivery",
                    "Systems Integration Delivery",
                    "Management Consulting",
                ]
            )
        )
        .values(supports_tiers=True)
    )
