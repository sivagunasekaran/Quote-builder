
from datetime import date

from pydantic import BaseModel, Field, model_validator


class QuoteLineUpdate(BaseModel):
    role_id: int = Field(gt=0)
    business_section_id: int = Field(gt=0)
    geo_location_id: int = Field(gt=0)

    tier_id: int | None
    employee_id: int | None

    start_date: date | None
    end_date: date | None

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError(
                "End date cannot be earlier than start date."
            )

        return self
