from fastapi import APIRouter

from app.api.v1.endpoints import (
    employees,
    roles,
    quotes,
    quote_lines,
)
from app.api.v1.endpoints import master_data



api_router = APIRouter()

api_router.include_router(employees.router)
api_router.include_router(roles.router)
api_router.include_router(quotes.router)
api_router.include_router(quote_lines.router)
api_router.include_router(master_data.router)