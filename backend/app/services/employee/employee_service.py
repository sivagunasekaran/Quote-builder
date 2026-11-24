
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.employee.employee import Employee


class DuplicateEmployeeError(Exception):
    pass


def create_employee(
    db: Session,
    employee_name: str,
    empower_user_id: str | None = None,
    email: str | None = None,
):
    # Normalize identifiers before checking.
    empower_user_id = (
        empower_user_id.strip() if empower_user_id else None
    )
    email = email.strip().lower() if email else None
    employee_name = employee_name.strip()

    try:
        # Check duplicate Empower User ID.
        if empower_user_id:
            existing = db.scalar(
                select(Employee).where(
                    Employee.empower_user_id == empower_user_id
                )
            )

            if existing:
                raise DuplicateEmployeeError(
                    "Employee with this Empower User ID already exists"
                )

        # Check duplicate email.
        if email:
            existing = db.scalar(
                select(Employee).where(
                    Employee.email == email
                )
            )

            if existing:
                raise DuplicateEmployeeError(
                    "Employee with this email already exists"
                )

        employee = Employee(
            acc_id=f"TEMP",
            employee_name=employee_name,
            empower_user_id=empower_user_id,
            email=email,
            status="ACTIVE",
        )

        db.add(employee)
        db.flush()

        # Generate permanent ACC ID from database primary key.
        employee.acc_id = f"ACC-{employee.id:03d}"

        db.commit()
        db.refresh(employee)

        return employee

    except IntegrityError as exc:
        db.rollback()

        raise DuplicateEmployeeError(
            "An employee with one of these identifiers already exists"
        ) from exc

    except Exception:
        db.rollback()
        raise


def get_all_employees(db: Session):
    statement = select(Employee).order_by(Employee.id)

    return list(db.scalars(statement).all())


def get_employee_by_acc_id(db: Session, acc_id: str):
    statement = select(Employee).where(
        Employee.acc_id == acc_id
    )

    return db.scalar(statement)
