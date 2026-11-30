
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RateCardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_section_id: int
    role_id: int
    geo_location_id: int
    tier_id: int
    tier_key: str
    year: int
    bill_rate: Decimal
    currency: str
