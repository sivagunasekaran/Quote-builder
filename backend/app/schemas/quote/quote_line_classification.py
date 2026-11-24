from datetime import date

from pydantic import BaseModel, Field


class QuoteLineClassificationUpdate(BaseModel):
    tier_id: int = Field(gt=0)
    geo_location_id: int = Field(gt=0)
    start_date: date | None = None
    end_date: date | None = None