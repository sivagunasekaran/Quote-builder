from pydantic import BaseModel, Field


class QuoteLineRoleUpdate(BaseModel):
    role_id: int = Field(gt=0)