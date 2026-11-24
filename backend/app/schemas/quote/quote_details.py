from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmployeeSummary(BaseModel):
    acc_id: str
    employee_name: str

    model_config = ConfigDict(from_attributes=True)


class QuoteLineDetailsResponse(BaseModel):
    id: int
    line_number: int

    role_id: int
    role_name: str

    tier_id: int | None
    tier_name: str | None

    geo_location_id: int | None
    geo_location_name: str | None

    employee: EmployeeSummary | None
    status: str

class QuoteDetailsResponse(BaseModel):
    id: int
    quote_number: str
    customer_name: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    lines: list[QuoteLineDetailsResponse]

    model_config = ConfigDict(from_attributes=True)