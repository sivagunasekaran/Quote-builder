
from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    Boolean,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class BusinessSection(Base):
    __tablename__ = "business_sections"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    section_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    supports_tiers: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="ACTIVE",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
