
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.role.role import Role
from app.models.employee.employee import Employee
from app.models.quote.tier import Tier
from app.models.quote.geo_location import GeoLocation
from app.models.position.position_registry import PositionRegistry


from app.services.position.position_registry_service import (
    allocate_position_acc_id,
    assign_employee_to_position,
    EmployeePositionConfirmationRequired,
    EmployeeAlreadyAssignedError,
    PositionRegistryNotFoundError,
)


class QuoteNotFoundError(Exception):
    pass


class QuoteLineNotFoundError(Exception):
    pass


class InvalidQuoteLineDataError(Exception):
    pass


class DuplicateQuoteLineError(Exception):
    pass


def _get_active_role(db: Session, role_id: int):
    role = db.scalar(
        select(Role).where(
            Role.id == role_id,
            Role.status == "ACTIVE",
        )
    )

    if not role:
        raise InvalidQuoteLineDataError(
            "Role does not exist or is inactive"
        )

    return role


def _get_active_employee(db: Session, employee_id: int):
    employee = db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.status == "ACTIVE",
        )
    )

    if not employee:
        raise InvalidQuoteLineDataError(
            "Employee does not exist or is inactive"
        )

    return employee


def _get_active_tier(db: Session, tier_id: int):
    tier = db.scalar(
        select(Tier).where(
            Tier.id == tier_id,
            Tier.status == "ACTIVE",
        )
    )

    if not tier:
        raise InvalidQuoteLineDataError(
            "Tier does not exist or is inactive"
        )

    return tier

def _update_start_date(db:Session,start_date:date,quote_line:QuoteLine):
    quote_line.start_date = start_date
    db.commit()
    db.refresh(quote_line)
    return quote_line

def _update_end_date(db:Session,end_date:date,quote_line:QuoteLine):
    quote_line.end_date = end_date
    db.commit()
    db.refresh(quote_line)
    return quote_line

def _get_active_geo_location(db: Session, geo_location_id: int):
    geo = db.scalar(
        select(GeoLocation).where(
            GeoLocation.id == geo_location_id,
            GeoLocation.status == "ACTIVE",
        )
    )

    # if not geo:
    #     raise InvalidQuoteLineDataError(
    #         "Geography does not exist or is inactive"
    #     )

    return geo


from datetime import date

def create_quote_line(
    db: Session,
    quote_number: str,
    line_number: int,
    role_id: int,
    tier_id: int | None = None,
    geo_location_id: int | None = None,
    employee_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    try:
        quote = db.scalar(
            select(Quote)
            .where(Quote.quote_number == quote_number)
            .with_for_update()
        )

        if not quote:
            raise QuoteNotFoundError("Quote not found")

        if quote.status != "DRAFT":
            raise InvalidQuoteLineDataError(
                "Only DRAFT quotes can be modified"
            )

        _get_active_role(db, role_id)
        _get_active_tier(db, tier_id)
        _get_active_geo_location(db, geo_location_id)

        # Check duplicate line number.
        existing_line = db.scalar(
            select(QuoteLine).where(
                QuoteLine.quote_id == quote.id,
                QuoteLine.line_number == line_number,
            )
        )

        if existing_line:
            raise DuplicateQuoteLineError(
                "This line number already exists in the quote"
            )

        employee = None

        if employee_id is not None:
            employee = _get_active_employee(db, employee_id)

            # A new quote line always gets a new position.
            # If this employee already has another position,
            # do not silently replace their existing ACC ID.
            existing_position = db.scalar(
                select(PositionRegistry).where(
                    PositionRegistry.employee_id == employee_id
                )
            )

            if existing_position:
                raise EmployeePositionConfirmationRequired(
                    employee_id=employee_id,
                    existing_acc_id=existing_position.position_acc_id,
                    target_acc_id=None,
                    quote_line_id=0,
                )

        # Create the quote line initially as unstaffed.
        line = QuoteLine(
            quote_id=quote.id,
            line_number=line_number,
            role_id=role_id,
            tier_id=tier_id,
            geo_location_id=geo_location_id,
            employee_id=employee_id,
            start_date=start_date,
            end_date=end_date,
        )

        db.add(line)
        db.flush()

        # Every new line receives a provisional position ACC ID.
        allocate_position_acc_id(
            db=db,
            quote_line_id=line.id,
        )

        # If an employee was supplied and has no existing position,
        # attach them to the newly allocated position.
        if employee is not None:
            assign_employee_to_position(
                db=db,
                quote_line_id=line.id,
                employee_id=employee_id,
            )

        db.commit()
        db.refresh(line)

        return line

    except IntegrityError as exc:
        db.rollback()
        raise DuplicateQuoteLineError(
            "Could not create quote line. Check for duplicate line number "
            "or conflicting position assignment."
        ) from exc

    except Exception:
        db.rollback()
        raise


def get_quote_lines(db: Session, quote_number: str):
    quote = db.scalar(
        select(Quote).where(
            Quote.quote_number == quote_number
        )
    )

    if not quote:
        raise QuoteNotFoundError("Quote not found")

    statement = (
        select(QuoteLine)
        .where(QuoteLine.quote_id == quote.id)
        .order_by(QuoteLine.line_number)
    )

    return list(db.scalars(statement).all())


def update_quote_line_employee(
    db: Session,
    line_id: int,
    employee_id: int | None,
):
    try:
        line = _get_editable_quote_line(db, line_id)

        if employee_id is None:
            # Unassign employee from this position.
            if line.position_acc_id:
                position = db.scalar(
                    select(PositionRegistry)
                    .where(
                        PositionRegistry.position_acc_id
                        == line.position_acc_id
                    )
                    .with_for_update()
                )

                if position and position.employee_id == line.employee_id:
                    position.employee_id = None

            line.employee_id = None
            line.status = "UNSTAFFED"

            db.commit()
            db.refresh(line)

            return line

        _get_active_employee(db, employee_id)

        # Delegate assignment and existing-position checks.
        assign_employee_to_position(
            db=db,
            quote_line_id=line_id,
            employee_id=employee_id,
        )

        db.commit()
        db.refresh(line)

        return line

    except Exception:
        db.rollback()
        raise


def _get_editable_quote_line(db: Session, line_id: int):
    line = db.scalar(
        select(QuoteLine)
        .where(QuoteLine.id == line_id)
        .with_for_update()
    )

    if not line:
        raise QuoteLineNotFoundError("Quote line not found")

    quote = db.scalar(
        select(Quote)
        .where(Quote.id == line.quote_id)
        .with_for_update()
    )

    if not quote:
        raise QuoteNotFoundError("Associated quote not found")

    if quote.status != "DRAFT":
        raise InvalidQuoteLineDataError(
            "Only DRAFT quotes can be modified"
        )

    return line


def update_quote_line_role(
    db: Session,
    line_id: int,
    role_id: int,
):
    try:
        line = _get_editable_quote_line(db, line_id)

        _get_active_role(db, role_id)

        line.role_id = role_id

        db.commit()
        db.refresh(line)

        return line

    except Exception:
        db.rollback()
        raise


def delete_quote_line(db: Session, line_id: int):
    try:
        line = _get_editable_quote_line(db, line_id)

        position = None

        if line.position_acc_id:
            position = db.scalar(
                select(PositionRegistry)
                .where(
                    PositionRegistry.position_acc_id
                    == line.position_acc_id
                )
                .with_for_update()
            )

        db.delete(line)
        db.flush()

        if position and position.status == "PROVISIONAL":
            remaining_reference = db.scalar(
                select(QuoteLine.id)
                .where(
                    QuoteLine.position_acc_id
                    == position.position_acc_id
                )
                .limit(1)
            )

            if remaining_reference is None:
                position.status = "VOID"

        db.commit()

        return True

    except Exception:
        db.rollback()
        raise


def update_quote_line_classification(
    db: Session,
    quote_number: str,
    line_id: int,
    tier_id: int,
    geo_location_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
):
    try:
        quote = db.scalar(
            select(Quote)
            .where(Quote.quote_number == quote_number)
            .with_for_update()
        )

        if not quote:
            raise QuoteNotFoundError("Quote not found")

        if quote.status != "DRAFT":
            raise InvalidQuoteLineDataError(
                "Only DRAFT quotes can be modified"
            )

        line = db.scalar(
            select(QuoteLine)
            .where(
                QuoteLine.id == line_id,
                QuoteLine.quote_id == quote.id,
            )
            .with_for_update()
        )

        if not line:
            raise QuoteLineNotFoundError(
                "Quote line not found in this quote"
            )

        _get_active_tier(db, tier_id)
        _get_active_geo_location(db, geo_location_id)
        _update_start_date(db,start_date,line) if start_date else None
        _update_end_date(db,end_date,line) if end_date else None

        line.tier_id = tier_id
        line.geo_location_id = geo_location_id

        db.commit()
        db.refresh(line)

        return line

    except Exception:
        db.rollback()
        raise
