
from uuid import uuid4
import pytest
from sqlalchemy import select, func

from app.models.employee.employee import Employee
from app.models.role.role import Role
from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.position.position_registry import PositionRegistry

from app.services.position.position_registry_service import (
    assign_employee_to_position,
)
from app.services.position.position_registry_service import (
    assign_employee_to_position,
    EmployeeAlreadyAssignedError,
)
from app.services.quote.quote_line_service import (
    update_quote_line_employee,
)
from app.services.quote.quote_line_service import (
    update_quote_line_employee,
    delete_quote_line,
)

def test_existing_employee_reuses_registered_acc_id(db):
    # Arrange: use the existing test employee.
    employee = db.get(Employee, 2)

    assert employee is not None
    assert employee.status == "ACTIVE"

    existing_position = db.scalar(
        select(PositionRegistry).where(
            PositionRegistry.employee_id == employee.id
        )
    )

    assert existing_position is not None
    assert existing_position.position_acc_id == "ACC-002"
    assert existing_position.status == "ISSUED"

    role = db.scalar(
        select(Role).where(Role.status == "ACTIVE").limit(1)
    )

    assert role is not None

    # Create an isolated DRAFT quote.
    quote = Quote(
        quote_number=f"TEST-{uuid4().hex[:12]}",
        status="DRAFT",
    )

    db.add(quote)
    db.flush()

    # Create a provisional position.
    provisional = PositionRegistry(
        position_acc_id=None,
        employee_id=None,
        resource_name=None,
        status="PROVISIONAL",
        originating_quote_id=quote.id,
    )

    db.add(provisional)
    db.flush()

    provisional.position_acc_id = f"ACC-{provisional.id:03d}"

    db.flush()

    # Create an unstaffed quote line referencing the provisional ID.
    line = QuoteLine(
        quote_id=quote.id,
        line_number=1,
        position_type="NEW",
        position_acc_id=provisional.position_acc_id,
        employee_id=None,
        resource_name=None,
        role_id=role.id,
        status="UNSTAFFED",
    )

    db.add(line)
    db.flush()

    # Act: assign the employee.
    result = assign_employee_to_position(
        db=db,
        quote_line_id=line.id,
        employee_id=employee.id,
    )

    # Assert: existing ACC ID is reused.
    assert result.position_acc_id == "ACC-002"

    assert line.position_acc_id == "ACC-002"
    assert line.position_type == "EXISTING"
    assert line.employee_id == employee.id
    assert line.resource_name == employee.employee_name
    assert line.status == "STAFFED"

    # Permanent registry mapping must remain unchanged.
    assert existing_position.employee_id == employee.id
    assert existing_position.status == "ISSUED"

    # No duplicate permanent registry entry was created.
    registry_count = db.scalar(
        select(func.count())
        .select_from(PositionRegistry)
        .where(PositionRegistry.employee_id == employee.id)
    )

    assert registry_count == 1

    # Unused provisional position should be voided.
    assert provisional.status == "VOID"


def test_new_employee_gets_provisional_position(db):
    # Arrange: create a new employee without a registry mapping.
    employee = Employee(
        acc_id=f"TEST-{uuid4().hex[:10]}",
        employee_name="Integration Test Employee",
        status="ACTIVE",
    )

    db.add(employee)
    db.flush()

    # Verify that the employee has no existing position mapping.
    existing_position = db.scalar(
        select(PositionRegistry).where(
            PositionRegistry.employee_id == employee.id
        )
    )

    assert existing_position is None

    role = db.scalar(
        select(Role).where(Role.status == "ACTIVE").limit(1)
    )

    assert role is not None

    # Create an isolated DRAFT quote.
    quote = Quote(
        quote_number=f"TEST-{uuid4().hex[:12]}",
        status="DRAFT",
    )

    db.add(quote)
    db.flush()

    # Create a provisional position.
    provisional = PositionRegistry(
        position_acc_id=None,
        employee_id=None,
        resource_name=None,
        status="PROVISIONAL",
        originating_quote_id=quote.id,
    )

    db.add(provisional)
    db.flush()

    provisional.position_acc_id = f"ACC-{provisional.id:03d}"
    db.flush()

    # Create an unstaffed quote line.
    line = QuoteLine(
        quote_id=quote.id,
        line_number=1,
        position_type="NEW",
        position_acc_id=provisional.position_acc_id,
        employee_id=None,
        resource_name=None,
        role_id=role.id,
        status="UNSTAFFED",
    )

    db.add(line)
    db.flush()

    # Act: assign the new employee.
    result = assign_employee_to_position(
        db=db,
        quote_line_id=line.id,
        employee_id=employee.id,
    )

    # Assert: employee is assigned to the provisional position.
    assert result.position_acc_id == provisional.position_acc_id

    assert line.position_type == "NEW"
    assert line.employee_id == employee.id
    assert line.resource_name == employee.employee_name
    assert line.status == "STAFFED"

    # Registry mapping should now belong to this employee.
    assert provisional.employee_id == employee.id
    assert provisional.resource_name == employee.employee_name
    assert provisional.status == "PROVISIONAL"

    # Exactly one registry mapping should exist for this employee.
    registry_count = db.scalar(
        select(func.count())
        .select_from(PositionRegistry)
        .where(PositionRegistry.employee_id == employee.id)
    )

    assert registry_count == 1

def test_same_employee_cannot_be_assigned_twice_in_same_quote(db):
    # Arrange: create a new employee.
    employee = Employee(
        acc_id=f"TEST-{uuid4().hex[:10]}",
        employee_name="Duplicate Assignment Test",
        status="ACTIVE",
    )
    db.add(employee)
    db.flush()

    role = db.scalar(
        select(Role).where(Role.status == "ACTIVE").limit(1)
    )
    assert role is not None

    quote = Quote(
        quote_number=f"TEST-{uuid4().hex[:12]}",
        status="DRAFT",
    )
    db.add(quote)
    db.flush()

    # Create two provisional positions.
    positions = []

    for line_number in (1, 2):
        position = PositionRegistry(
            position_acc_id=None,
            employee_id=None,
            resource_name=None,
            status="PROVISIONAL",
            originating_quote_id=quote.id,
        )
        db.add(position)
        db.flush()

        position.position_acc_id = f"ACC-{position.id:03d}"
        db.flush()

        line = QuoteLine(
            quote_id=quote.id,
            line_number=line_number,
            position_type="NEW",
            position_acc_id=position.position_acc_id,
            employee_id=None,
            resource_name=None,
            role_id=role.id,
            status="UNSTAFFED",
        )
        db.add(line)
        db.flush()

        positions.append((position, line))

    first_position, first_line = positions[0]
    second_position, second_line = positions[1]

    # Act 1: first assignment should succeed.
    first_result = assign_employee_to_position(
        db=db,
        quote_line_id=first_line.id,
        employee_id=employee.id,
    )

    assert first_result.employee_id == employee.id
    assert first_line.status == "STAFFED"

    # Act 2: assigning the same employee to another line must fail.
    with pytest.raises(EmployeeAlreadyAssignedError):
        assign_employee_to_position(
            db=db,
            quote_line_id=second_line.id,
            employee_id=employee.id,
        )

    # Assert: original assignment remains unchanged.
    assert first_line.employee_id == employee.id
    assert first_line.status == "STAFFED"

    # Second position must remain unassigned.
    assert second_line.employee_id is None
    assert second_line.status == "UNSTAFFED"
    assert second_position.employee_id is None
    assert second_position.status == "PROVISIONAL"

    # Exactly one permanent registry mapping exists.
    registry_count = db.scalar(
        select(func.count())
        .select_from(PositionRegistry)
        .where(PositionRegistry.employee_id == employee.id)
    )
    assert registry_count == 1

def test_unassign_employee_preserves_permanent_acc_id(db):
    employee = None
    quote = None

    try:
        # Arrange: create a new employee.
        employee = Employee(
            acc_id=f"TEST-{uuid4().hex[:10]}",
            employee_name="Unassignment Test Employee",
            status="ACTIVE",
        )
        db.add(employee)
        db.flush()

        # Give the employee an existing permanent ACC ID.
        permanent_position = PositionRegistry(
            position_acc_id=None,
            employee_id=employee.id,
            resource_name=employee.employee_name,
            status="ISSUED",
        )
        db.add(permanent_position)
        db.flush()

        permanent_position.position_acc_id = (
            f"ACC-{permanent_position.id:03d}"
        )
        db.flush()

        permanent_acc_id = permanent_position.position_acc_id

        role = db.scalar(
            select(Role).where(Role.status == "ACTIVE").limit(1)
        )
        assert role is not None

        # Create a draft quote.
        quote = Quote(
            quote_number=f"TEST-{uuid4().hex[:12]}",
            status="DRAFT",
        )
        db.add(quote)
        db.flush()

        # Create a provisional position.
        provisional = PositionRegistry(
            position_acc_id=None,
            employee_id=None,
            resource_name=None,
            status="PROVISIONAL",
            originating_quote_id=quote.id,
        )
        db.add(provisional)
        db.flush()

        provisional.position_acc_id = (
            f"ACC-{provisional.id:03d}"
        )
        db.flush()

        original_position_acc_id = provisional.position_acc_id

        # Create an unstaffed quote line.
        line = QuoteLine(
            quote_id=quote.id,
            line_number=1,
            position_type="NEW",
            position_acc_id=original_position_acc_id,
            employee_id=None,
            resource_name=None,
            role_id=role.id,
            status="UNSTAFFED",
        )
        db.add(line)
        db.flush()

        line_id = line.id
        employee_id = employee.id
        quote_id = quote.id

        # Act 1: assign the employee.
        assigned_line = update_quote_line_employee(
            db=db,
            line_id=line_id,
            employee_id=employee_id,
        )

        assert assigned_line.employee_id == employee_id
        assert assigned_line.position_acc_id == permanent_acc_id
        assert assigned_line.status == "STAFFED"

        # Act 2: unassign the employee.
        unassigned_line = update_quote_line_employee(
            db=db,
            line_id=line_id,
            employee_id=None,
        )

        # Assert: quote line is unstaffed.
        assert unassigned_line.employee_id is None
        assert unassigned_line.resource_name is None
        assert unassigned_line.status == "UNSTAFFED"
        assert unassigned_line.position_type == "NEW"

        # A fresh provisional position must be allocated.
        assert unassigned_line.position_acc_id is not None
        assert unassigned_line.position_acc_id != permanent_acc_id
        assert unassigned_line.position_acc_id != original_position_acc_id

        fresh_position = db.scalar(
            select(PositionRegistry).where(
                PositionRegistry.position_acc_id
                == unassigned_line.position_acc_id
            )
        )

        assert fresh_position is not None
        assert fresh_position.employee_id is None
        assert fresh_position.status == "PROVISIONAL"

        # Permanent employee mapping must remain unchanged.
        preserved_mapping = db.scalar(
            select(PositionRegistry).where(
                PositionRegistry.employee_id == employee_id
            )
        )

        assert preserved_mapping is not None
        assert preserved_mapping.position_acc_id == permanent_acc_id
        assert preserved_mapping.status == "ISSUED"

    finally:
        # The service commits internally, so explicitly clean up
        # only records created by this test.
        db.rollback()

        if quote is not None and employee is not None:
            db.query(QuoteLine).filter(
                QuoteLine.quote_id == quote.id
            ).delete(synchronize_session=False)

            db.flush()

            db.query(PositionRegistry).filter(
                (
                    PositionRegistry.employee_id == employee.id
                ) | (
                    PositionRegistry.originating_quote_id == quote.id
                )
            ).delete(synchronize_session=False)

            db.flush()

            db.query(Quote).filter(
                Quote.id == quote.id
            ).delete(synchronize_session=False)

            db.query(Employee).filter(
                Employee.id == employee.id
            ).delete(synchronize_session=False)

            db.commit()

def test_delete_quote_line_preserves_permanent_employee_mapping(db):
    employee = None
    quote = None

    try:
        # Arrange: create employee and permanent registry mapping.
        employee = Employee(
            acc_id=f"TEST-{uuid4().hex[:10]}",
            employee_name="Deletion Test Employee",
            status="ACTIVE",
        )
        db.add(employee)
        db.flush()

        permanent_position = PositionRegistry(
            position_acc_id=None,
            employee_id=employee.id,
            resource_name=employee.employee_name,
            status="ISSUED",
        )
        db.add(permanent_position)
        db.flush()

        permanent_position.position_acc_id = (
            f"ACC-{permanent_position.id:03d}"
        )
        db.flush()

        permanent_acc_id = permanent_position.position_acc_id

        role = db.scalar(
            select(Role).where(Role.status == "ACTIVE").limit(1)
        )
        assert role is not None

        quote = Quote(
            quote_number=f"TEST-{uuid4().hex[:12]}",
            status="DRAFT",
        )
        db.add(quote)
        db.flush()

        provisional = PositionRegistry(
            position_acc_id=None,
            employee_id=None,
            resource_name=None,
            status="PROVISIONAL",
            originating_quote_id=quote.id,
        )
        db.add(provisional)
        db.flush()

        provisional.position_acc_id = (
            f"ACC-{provisional.id:03d}"
        )
        db.flush()

        line = QuoteLine(
            quote_id=quote.id,
            line_number=1,
            position_type="NEW",
            position_acc_id=provisional.position_acc_id,
            employee_id=None,
            resource_name=None,
            role_id=role.id,
            status="UNSTAFFED",
        )
        db.add(line)
        db.flush()

        line_id = line.id
        employee_id = employee.id
        quote_id = quote.id
        provisional_acc_id = provisional.position_acc_id

        # Act 1: assign the employee.
        assigned_line = update_quote_line_employee(
            db=db,
            line_id=line_id,
            employee_id=employee_id,
        )

        assert assigned_line.position_acc_id == permanent_acc_id
        assert assigned_line.status == "STAFFED"

        # Act 2: delete the quote line.
        result = delete_quote_line(
            db=db,
            line_id=line_id,
        )

        assert result is True

        # Assert: quote line has been deleted.
        deleted_line = db.get(QuoteLine, line_id)
        assert deleted_line is None

        # Permanent employee mapping must survive.
        preserved_position = db.scalar(
            select(PositionRegistry).where(
                PositionRegistry.employee_id == employee_id
            )
        )

        assert preserved_position is not None
        assert preserved_position.position_acc_id == permanent_acc_id
        assert preserved_position.status == "ISSUED"

        # The original provisional position should be voided
        # because it is no longer referenced or assigned.
        old_provisional = db.scalar(
            select(PositionRegistry).where(
                PositionRegistry.position_acc_id == provisional_acc_id
            )
        )

        assert old_provisional is not None
        assert old_provisional.status == "VOID"

    finally:
        # delete_quote_line() commits internally.
        # Explicitly remove only records created by this test.
        db.rollback()

        if quote is not None and employee is not None:
            db.query(QuoteLine).filter(
                QuoteLine.quote_id == quote.id
            ).delete(synchronize_session=False)

            db.flush()

            db.query(PositionRegistry).filter(
                (
                    PositionRegistry.employee_id == employee.id
                ) | (
                    PositionRegistry.originating_quote_id == quote.id
                )
            ).delete(synchronize_session=False)

            db.flush()

            db.query(Quote).filter(
                Quote.id == quote.id
            ).delete(synchronize_session=False)

            db.query(Employee).filter(
                Employee.id == employee.id
            ).delete(synchronize_session=False)

            db.commit()

def test_shared_provisional_position_is_voided_only_after_last_reference(db):
    quote = None

    try:
        # Arrange: create a draft quote.
        quote = Quote(
            quote_number=f"TEST-{uuid4().hex[:12]}",
            status="DRAFT",
        )
        db.add(quote)
        db.flush()

        role = db.scalar(
            select(Role).where(Role.status == "ACTIVE").limit(1)
        )
        assert role is not None

        # Create one provisional position.
        position = PositionRegistry(
            position_acc_id=None,
            employee_id=None,
            resource_name=None,
            status="PROVISIONAL",
            originating_quote_id=quote.id,
        )
        db.add(position)
        db.flush()

        position.position_acc_id = f"ACC-{position.id:03d}"
        db.flush()

        shared_acc_id = position.position_acc_id

        # Create two quote lines referencing the same position.
        first_line = QuoteLine(
            quote_id=quote.id,
            line_number=1,
            position_type="NEW",
            position_acc_id=shared_acc_id,
            role_id=role.id,
            status="UNSTAFFED",
        )

        second_line = QuoteLine(
            quote_id=quote.id,
            line_number=2,
            position_type="NEW",
            position_acc_id=shared_acc_id,
            role_id=role.id,
            status="UNSTAFFED",
        )

        db.add_all([first_line, second_line])
        db.flush()

        first_line_id = first_line.id
        second_line_id = second_line.id
        quote_id = quote.id

        # Act 1: delete the first quote line.
        delete_quote_line(db=db, line_id=first_line_id)

        # Assert: position must remain PROVISIONAL because
        # the second quote line still references it.
        db.refresh(position)
        assert position.status == "PROVISIONAL"

        remaining_line = db.get(QuoteLine, second_line_id)
        assert remaining_line is not None
        assert remaining_line.position_acc_id == shared_acc_id

        # Act 2: delete the second (last referencing) line.
        delete_quote_line(db=db, line_id=second_line_id)

        # Assert: position should now become VOID.
        db.refresh(position)
        assert position.status == "VOID"

    finally:
        # delete_quote_line commits internally.
        # Clean up only records created by this test.
        db.rollback()

        if quote is not None:
            db.query(QuoteLine).filter(
                QuoteLine.quote_id == quote.id
            ).delete(synchronize_session=False)

            db.flush()

            db.query(PositionRegistry).filter(
                PositionRegistry.originating_quote_id == quote.id
            ).delete(synchronize_session=False)

            db.flush()

            db.query(Quote).filter(
                Quote.id == quote.id
            ).delete(synchronize_session=False)

            db.commit()
