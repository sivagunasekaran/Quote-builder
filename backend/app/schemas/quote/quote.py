from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class QuoteCreate(BaseModel):
    quote_number: str = Field(min_length=3, max_length=50)
    customer_name: str | None = Field(default=None, max_length=150)


class QuoteResponse(BaseModel):
    id: int
    quote_number: str
    customer_name: str | None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)