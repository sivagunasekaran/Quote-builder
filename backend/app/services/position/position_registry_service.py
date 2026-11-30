
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from app.models.employee.employee import Employee
from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.position.position_registry import PositionRegistry


class PositionRegistryNotFoundError(Exception):
    pass


class EmployeePositionConfirmationRequired(Exception):
    """Raised when an employee already belongs to a different position."""

    def __init__(
        self,
        employee_id: int,
        existing_acc_id: str,
        target_acc_id: str,
        quote_line_id: int,
    ):
        self.employee_id = employee_id
        self.existing_acc_id = existing_acc_id
        self.target_acc_id = target_acc_id
        self.quote_line_id = quote_line_id

        super().__init__(
            f"Employee {employee_id} already has position "
            f"{existing_acc_id}. Manual confirmation is required."
        )


class EmployeeAlreadyAssignedError(Exception):
    pass


def _get_locked_quote_line(
    db: Session,
    quote_line_id: int,
) -> tuple[QuoteLine, Quote]:
    """Retrieve and lock a quote line and its parent quote."""

    line = db.scalar(
        select(QuoteLine)
        .where(QuoteLine.id == quote_line_id)
        .with_for_update()
    )

    if not line:
        raise ValueError("Quote line not found")

    quote = db.scalar(
        select(Quote)
        .where(Quote.id == line.quote_id)
        .with_for_update()
    )

    if not quote:
        raise ValueError("Associated quote not found")

    if quote.status != "DRAFT":
        raise ValueError("Only DRAFT quotes can be modified")

    return line, quote


def allocate_position_acc_id(
    db: Session,
    quote_line_id: int,
) -> PositionRegistry:
    """
    Allocate a provisional ACC ID for a quote line.

    The caller owns the transaction and must commit or roll back.
    """

    line, quote = _get_locked_quote_line(db, quote_line_id)

    # Reuse an existing registry entry when the line already has an ACC ID.
    if line.position_acc_id:
        position = db.scalar(
            select(PositionRegistry)
            .where(
                PositionRegistry.position_acc_id == line.position_acc_id
            )
            .with_for_update()
        )

        if not position:
            raise PositionRegistryNotFoundError(
                f"Registry entry {line.position_acc_id} was not found"
            )

        if position.status in ("VOID", "RETIRED"):
            raise ValueError(
                f"Position {position.position_acc_id} is unavailable"
            )

        return position

    # Create a new provisional position.
    position = PositionRegistry(
        position_acc_id=None,
        employee_id=None,
        resource_name=line.resource_name,
        status="PROVISIONAL",
        originating_quote_id=quote.id,
    )

    db.add(position)
    db.flush()

    # Generate ACC ID using the database-generated primary key.
    position.position_acc_id = f"ACC-{position.id:03d}"

    # Link the position to the quote line.
    line.position_acc_id = position.position_acc_id

    db.flush()

    return position

def assign_employee_to_position(
    db: Session,
    quote_line_id: int,
    employee_id: int,
) -> PositionRegistry:
    """
    Assign an employee to a quote-line position.

    Reuses the employee's existing registered ACC ID when available.
    Otherwise, assigns the employee to the line's provisional position.

    The caller owns the transaction and must commit or roll back.
    """

    line, quote = _get_locked_quote_line(db, quote_line_id)

    # Validate employee.
    employee = db.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .with_for_update()
    )

    if not employee or employee.status != "ACTIVE":
        raise ValueError("Employee does not exist or is inactive")

    # Prevent the same employee from occupying multiple positions
    # within the same quote, regardless of role.
    duplicate_assignment = db.scalar(
        select(QuoteLine.id)
        .where(
            QuoteLine.quote_id == quote.id,
            QuoteLine.employee_id == employee_id,
            QuoteLine.id != line.id,
        )
        .limit(1)
    )

    if duplicate_assignment is not None:
        raise EmployeeAlreadyAssignedError(
            f"Employee {employee_id} is already assigned "
            f"to another position in quote {quote.quote_number}"
        )

    # Find the employee's permanent registry mapping.
    existing_position = db.scalar(
        select(PositionRegistry)
        .where(PositionRegistry.employee_id == employee_id)
        .with_for_update()
    )

    # CASE 1: Employee already has a registered ACC ID.
    if existing_position:
        if existing_position.status in ("VOID", "RETIRED"):
            raise ValueError(
                f"Employee's registered position "
                f"{existing_position.position_acc_id} is unavailable"
            )

        # Reuse the existing registered position.
        old_target_acc_id = line.position_acc_id

        line.position_acc_id = existing_position.position_acc_id
        line.position_type = "EXISTING"
        line.employee_id = employee_id
        line.resource_name = employee.employee_name
        line.status = "STAFFED"

        existing_position.resource_name = employee.employee_name

        db.flush()

        # Void the unused provisional position, but only when no
        # other quote line references it and it has no employee.
        if (
            old_target_acc_id
            and old_target_acc_id != existing_position.position_acc_id
        ):
            unused_position = db.scalar(
                select(PositionRegistry)
                .where(
                    PositionRegistry.position_acc_id == old_target_acc_id
                )
                .with_for_update()
            )

            if (
                unused_position
                and unused_position.status == "PROVISIONAL"
                and unused_position.employee_id is None
            ):
                remaining_reference = db.scalar(
                    select(QuoteLine.id)
                    .where(
                        QuoteLine.position_acc_id == old_target_acc_id
                    )
                    .limit(1)
                )

                if remaining_reference is None:
                    unused_position.status = "VOID"

        db.flush()
        return existing_position

    # CASE 2: Employee has no existing registered ACC ID.
    if not line.position_acc_id:
        raise ValueError(
            "This quote line does not have an allocated position ACC ID"
        )

    target_position = db.scalar(
        select(PositionRegistry)
        .where(
            PositionRegistry.position_acc_id == line.position_acc_id
        )
        .with_for_update()
    )

    if not target_position:
        raise PositionRegistryNotFoundError(
            f"Position {line.position_acc_id} was not found"
        )

    if target_position.status != "PROVISIONAL":
        raise ValueError(
            "A new employee can only be assigned to a provisional position"
        )

    if (
        target_position.employee_id is not None
        and target_position.employee_id != employee_id
    ):
        raise EmployeeAlreadyAssignedError(
            "This position is already assigned to another employee"
        )

    # Register the employee against this new position.
    target_position.employee_id = employee_id
    target_position.resource_name = employee.employee_name

    line.position_type = "NEW"
    line.employee_id = employee_id
    line.resource_name = employee.employee_name
    line.status = "STAFFED"

    db.flush()

    return target_position

def issue_positions_for_quote(
    db: Session,
    quote_id: int,
) -> int:
    """
    Issue all provisional positions referenced by a quote.

    Includes staffed and unstaffed positions.

    The caller owns the transaction.
    """

    quote = db.scalar(
        select(Quote)
        .where(Quote.id == quote_id)
        .with_for_update()
    )

    if not quote:
        raise ValueError("Quote not found")

    if quote.status != "DRAFT":
        raise ValueError("Only DRAFT quotes can issue positions")

    lines = list(
        db.scalars(
            select(QuoteLine)
            .where(QuoteLine.quote_id == quote_id)
            .with_for_update()
        ).all()
    )

    position_acc_ids = [
        line.position_acc_id
        for line in lines
        if line.position_acc_id is not None
    ]

    if not position_acc_ids:
        return 0

    result = db.execute(
        update(PositionRegistry)
        .where(
            PositionRegistry.position_acc_id.in_(position_acc_ids),
            PositionRegistry.status == "PROVISIONAL",
        )
        .values(
            status="ISSUED",
            issued_at=func.now(),
        )
        .execution_options(synchronize_session=False)
    )

    return result.rowcount or 0


def confirm_employee_position_assignment(
    db: Session,
    quote_line_id: int,
    employee_id: int,
    existing_position_acc_id: str,
    target_position_acc_id: str,
) -> PositionRegistry:
    """
    Confirm that a quote line should use an employee's existing ACC ID.

    The caller owns the transaction and must commit or roll back.
    """

    line, quote = _get_locked_quote_line(db, quote_line_id)

    # Verify that the quote line still references the expected target.
    if line.position_acc_id != target_position_acc_id:
        raise ValueError(
            "The quote line position has changed. Refresh and try again."
        )

    # Lock employee.
    employee = db.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .with_for_update()
    )

    if not employee or employee.status != "ACTIVE":
        raise ValueError("Employee does not exist or is inactive")

    # Lock the employee's current position.
    existing_position = db.scalar(
        select(PositionRegistry)
        .where(PositionRegistry.employee_id == employee_id)
        .with_for_update()
    )

    if not existing_position:
        raise ValueError(
            "Employee no longer has an existing registered position"
        )

    if existing_position.position_acc_id != existing_position_acc_id:
        raise ValueError(
            "Employee's existing ACC ID has changed. "
            "Refresh and confirm again."
        )

    if existing_position.status in ("VOID", "RETIRED"):
        raise ValueError(
            "Employee's existing position is not available"
        )

    # Lock the provisional target position.
    target_position = db.scalar(
        select(PositionRegistry)
        .where(
            PositionRegistry.position_acc_id == target_position_acc_id
        )
        .with_for_update()
    )

    if not target_position:
        raise PositionRegistryNotFoundError(
            f"Target position {target_position_acc_id} was not found"
        )

    if target_position.status != "PROVISIONAL":
        raise ValueError(
            "Only provisional positions can be replaced during confirmation"
        )

    if (
        target_position.employee_id is not None
        and target_position.employee_id != employee_id
    ):
        raise EmployeeAlreadyAssignedError(
            "Target position is already assigned to another employee"
        )

    if existing_position.position_acc_id == target_position.position_acc_id:
        raise ValueError(
            "The employee already belongs to the target position"
        )

    # Replace the provisional ACC ID with the employee's existing ACC ID.
    line.position_acc_id = existing_position.position_acc_id
    line.employee_id = employee_id
    line.resource_name = employee.employee_name
    line.status = "STAFFED"

    existing_position.resource_name = employee.employee_name

    db.flush()

    # Void the unused provisional position if no other quote line references it.
    remaining_reference = db.scalar(
        select(QuoteLine.id)
        .where(
            QuoteLine.position_acc_id == target_position.position_acc_id
        )
        .limit(1)
    )

    if (
        remaining_reference is None
        and target_position.employee_id is None
        and target_position.status == "PROVISIONAL"
    ):
        target_position.status = "VOID"

    db.flush()

    return existing_position
