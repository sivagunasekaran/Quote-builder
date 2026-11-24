
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.employee.employee import (
    EmployeeCreate,
    EmployeeResponse,
)
from app.services.employee.employee_service import (
    create_employee,
    get_all_employees,
    get_employee_by_acc_id,
    DuplicateEmployeeError,
)


router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


@router.post(
    "/",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_employee(
    employee_data: EmployeeCreate,
    db: Session = Depends(get_db),
):
    try:
        employee = create_employee(
            db=db,
            employee_name=employee_data.employee_name,
            empower_user_id=employee_data.empower_user_id,
            email=employee_data.email,
        )

        return employee

    except DuplicateEmployeeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=list[EmployeeResponse],
)
def list_employees(
    db: Session = Depends(get_db),
):
    return get_all_employees(db)


@router.get(
    "/{acc_id}",
    response_model=EmployeeResponse,
)
def get_employee(
    acc_id: str,
    db: Session = Depends(get_db),
):
    employee = get_employee_by_acc_id(
        db=db,
        acc_id=acc_id,
    )

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    return employee
