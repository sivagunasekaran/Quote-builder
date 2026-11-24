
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
        target_acc_id: str | None,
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


def allocate_position_acc_id(
    db: Session,
    quote_line_id: int,
) -> PositionRegistry:
    """
    Allocate a provisional ACC ID for a quote line.

    The caller owns the transaction and must commit or roll back.
    """

    # Lock the quote line to prevent concurrent allocation.
    line = db.scalar(
        select(QuoteLine)
        .where(QuoteLine.id == quote_line_id)
        .with_for_update()
    )

    if not line:
        raise ValueError("Quote line not found")

    # Ensure the associated quote is still editable.
    quote = db.scalar(
        select(Quote)
        .where(Quote.id == line.quote_id)
        .with_for_update()
    )

    if not quote:
        raise ValueError("Associated quote not found")

    if quote.status != "DRAFT":
        raise ValueError("Only DRAFT quotes can allocate positions")

    # If this line already has an ACC ID, reuse its registry entry.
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

        return position

    # New position: create a provisional registry entry.
    position = PositionRegistry(
        position_acc_id=None,
        employee_id=None,
        resource_name=line.resource_name,
        status="PROVISIONAL",
        originating_quote_id=quote.id,
    )

    db.add(position)

    # Flush obtains the auto-incremented primary key.
    db.flush()

    # Generate the position ACC ID from the registry primary key.
    position.position_acc_id = f"ACC-{position.id:03d}"

    # Link the quote line to its position.
    line.position_acc_id = position.position_acc_id

    db.flush()

    return position


def assign_employee_to_position(
    db: Session,
    quote_line_id: int,
    employee_id: int,
) -> PositionRegistry:
    """
    Attach an employee to the position associated with a quote line.

    An employee who already has another registered position must go
    through the separate manual-confirmation workflow.
    """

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

    if not quote or quote.status != "DRAFT":
        raise ValueError("Only DRAFT quotes can be modified")

    if not line.position_acc_id:
        raise ValueError(
            "This quote line does not have an allocated position ACC ID"
        )

    employee = db.scalar(
        select(Employee)
        .where(Employee.id == employee_id)
        .with_for_update()
    )

    if not employee or employee.status != "ACTIVE":
        raise ValueError("Employee does not exist or is inactive")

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

    # Check whether this employee already has a registered position.
    existing_position = db.scalar(
        select(PositionRegistry)
        .where(PositionRegistry.employee_id == employee_id)
        .with_for_update()
    )

    if existing_position:
        if (
            existing_position.position_acc_id
            != target_position.position_acc_id
        ):
            raise EmployeePositionConfirmationRequired(
                employee_id=employee_id,
                existing_acc_id=existing_position.position_acc_id,
                target_acc_id=target_position.position_acc_id,
                quote_line_id=quote_line_id,
            )

        # Employee already belongs to this exact position.
        line.employee_id = employee_id
        line.status = "STAFFED"
        line.resource_name = employee.employee_name

        target_position.resource_name = employee.employee_name

        db.flush()
        return target_position

    # Do not overwrite a position already assigned to another employee.
    if (
        target_position.employee_id is not None
        and target_position.employee_id != employee_id
    ):
        raise EmployeeAlreadyAssignedError(
            "This position is already assigned to another employee"
        )

    # Employee has no registered position. Attach them to this one.
    target_position.employee_id = employee_id
    target_position.resource_name = employee.employee_name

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

    This includes staffed and unstaffed quote lines.
    The caller owns the transaction and must commit or roll back.
    """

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
    Confirm that a quote line should use an employee's existing position.

    The caller owns the transaction and must commit or roll back.
    """

    # Lock quote line.
    line = db.scalar(
        select(QuoteLine)
        .where(QuoteLine.id == quote_line_id)
        .with_for_update()
    )

    if not line:
        raise ValueError("Quote line not found")

    # Lock associated quote.
    quote = db.scalar(
        select(Quote)
        .where(Quote.id == line.quote_id)
        .with_for_update()
    )

    if not quote or quote.status != "DRAFT":
        raise ValueError("Only DRAFT quotes can be modified")

    # Confirm the quote line still references the expected target.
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

    # Find and lock the employee's existing position.
    existing_position = db.scalar(
        select(PositionRegistry)
        .where(PositionRegistry.employee_id == employee_id)
        .with_for_update()
    )

    if not existing_position:
        raise ValueError(
            "Employee no longer has an existing registered position"
        )

    # Prevent stale or incorrect confirmation.
    if existing_position.position_acc_id != existing_position_acc_id:
        raise ValueError(
            "Employee's existing ACC ID has changed. Refresh and confirm again."
        )

    if existing_position.status in ("VOID", "RETIRED"):
        raise ValueError(
            "Employee's existing position is not available for assignment"
        )

    # Lock the provisional position currently linked to the line.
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

    # Do not replace a position already assigned to another employee.
    if (
        target_position.employee_id is not None
        and target_position.employee_id != employee_id
    ):
        raise ValueError(
            "Target position is already assigned to another employee"
        )

    # The employee's existing position becomes the quote line position.
    line.position_acc_id = existing_position.position_acc_id
    line.employee_id = employee_id
    line.resource_name = employee.employee_name
    line.status = "STAFFED"

    existing_position.resource_name = employee.employee_name

    db.flush()

    # The old provisional position may be voided only when:
    # 1. It is still PROVISIONAL.
    # 2. No quote lines reference it anymore.
    # 3. It has no employee assigned.
    if (
        target_position.position_acc_id
        != existing_position.position_acc_id
        and target_position.status == "PROVISIONAL"
        and target_position.employee_id is None
    ):
        remaining_reference = db.scalar(
            select(QuoteLine.id)
            .where(
                QuoteLine.position_acc_id
                == target_position.position_acc_id
            )
            .limit(1)
        )

        if remaining_reference is None:
            target_position.status = "VOID"

    db.flush()

    return existing_position
