
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from datetime import date


class QuoteCreate(BaseModel):
    quote_number: str
    customer_name: str | None = None
    delivery_lead: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    year: int = 2026
    rate_card_year: int = Field(ge=2000, le=2100)
    budget: Decimal | None = None

    
    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date")
        return self

    
class QuoteResponse(BaseModel):
    id: int
    quote_number: str
    customer_name: str | None = None

    delivery_lead: str | None = None
    start_date: date | None = None
    end_date: date | None = None

    year: int
    rate_card_year: int | None
    convention: str
    budget: Decimal | None

    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
