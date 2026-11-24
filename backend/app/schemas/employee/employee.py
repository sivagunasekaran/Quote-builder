
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)


class EmployeeCreate(BaseModel):
    employee_name: str = Field(
        min_length=2,
        max_length=150
    )

    empower_user_id: str | None = None
    email: EmailStr | None = None

    @model_validator(mode="after")
    def validate_employee_identity(self):
        if not self.empower_user_id and not self.email:
            raise ValueError(
                "Provide either Empower User ID or email"
            )

        return self


class EmployeeResponse(BaseModel):
    id: int
    acc_id: str
    employee_name: str
    empower_user_id: str | None
    email: str | None
    status: str

    model_config = ConfigDict(from_attributes=True)