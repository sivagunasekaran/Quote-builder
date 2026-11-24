
from datetime import date

from pydantic import BaseModel, ConfigDict


class EmployeeRoleCreate(BaseModel):
    employee_id: int
    role_id: int
    effective_from: date
    effective_to: date | None = None


class EmployeeRoleResponse(BaseModel):
    id: int
    employee_id: int
    role_id: int
    effective_from: date
    effective_to: date | None
    status: str

    model_config = ConfigDict(from_attributes=True)
