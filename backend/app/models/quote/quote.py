
from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    String,
    Date,
    DateTime,
    Integer,
    Numeric,
    ForeignKey,
    func,
    Column
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

from sqlalchemy import ForeignKey


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    quote_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    customer_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    # Quote setup
    art: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    delivery_lead: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    default_geo_location_id: Mapped[int | None] = mapped_column(
        ForeignKey("geo_locations.id"),
        nullable=True,
        index=True
    )

    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=2026
    )

    convention: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ail"
    )

    budget: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    revenue: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="DRAFT",
        nullable=False
    )

    rate_card_year = Column(
    Integer,
    nullable=True,
    )      

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    