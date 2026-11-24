
from pydantic import BaseModel, ConfigDict, Field


class RoleCreate(BaseModel):
    role_name: str = Field(
        min_length=2,
        max_length=100
    )

    description: str | None = None


class RoleResponse(BaseModel):
    id: int
    role_name: str
    description: str | None
    status: str

    model_config = ConfigDict(from_attributes=True)
