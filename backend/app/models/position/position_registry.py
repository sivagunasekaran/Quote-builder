
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class PositionRegistry(Base):
    __tablename__ = "position_registry"

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            name="uq_position_registry_employee_id",
        ),
        UniqueConstraint(
            "position_acc_id",
            name="uq_position_registry_position_acc_id",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    # Generated after the database assigns the registry ID.
    position_acc_id: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    # One employee can have only one registered position.
    # NULL is allowed for an unstaffed position.
    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id"),
        nullable=True,
        index=True,
    )

    resource_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PROVISIONAL",
        nullable=False,
    )

    originating_quote_id: Mapped[int | None] = mapped_column(
        ForeignKey("quotes.id"),
        nullable=True,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    issued_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
