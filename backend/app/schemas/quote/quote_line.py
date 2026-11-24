from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from datetime import date


class QuoteLineCreate(BaseModel):
    line_number: int = Field(gt=0)
    role_id: int = Field(gt=0)

    tier_id: int | None = Field(default=None, gt=0)
    geo_location_id: int | None = Field(default=None, gt=0)
    employee_id: int | None = Field(default=None, gt=0)

    start_date: date | None = None
    end_date: date | None = None

class QuoteLineAssignment(BaseModel):
    # Supply an employee ID to assign, or null to unassign.
    employee_id: int | None



class QuoteLineResponse(BaseModel):
    id: int
    quote_id: int
    line_number: int

    position_type: str
    position_acc_id: str | None = None
    resource_name: str | None = None

    role_id: int
    tier_id: int | None = None
    geo_location_id: int | None = None

    employee_id: int | None = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QuoteLinePositionConfirmation(BaseModel):
    employee_id: int = Field(gt=0)

    # The employee's existing registered position.
    existing_position_acc_id: str = Field(
        min_length=1,
        max_length=30,
    )

    # The provisional position currently linked to this quote line.
    target_position_acc_id: str = Field(
        min_length=1,
        max_length=30,
    )
