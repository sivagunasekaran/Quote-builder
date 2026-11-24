from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.role.role import Role
from app.models.employee.employee import Employee
from app.models.quote.tier import Tier
from app.models.quote.geo_location import GeoLocation


class QuoteNotFoundError(Exception):
    pass


def get_quote_details(db: Session, quote_number: str):

    # Step 1: Retrieve quote header
    quote = db.scalar(
        select(Quote).where(
            Quote.quote_number == quote_number
        )
    )

    if not quote:
        raise QuoteNotFoundError("Quote not found")

    # Step 2: Retrieve quote lines with role and employee details
    statement = (
            select(QuoteLine, Role, Employee, Tier, GeoLocation)
            .join(Role, QuoteLine.role_id == Role.id)
            .outerjoin(Employee, QuoteLine.employee_id == Employee.id)
            .outerjoin(Tier, QuoteLine.tier_id == Tier.id)
            .outerjoin(
                GeoLocation,
                QuoteLine.geo_location_id == GeoLocation.id
            )
            .where(QuoteLine.quote_id == quote.id)
            .order_by(QuoteLine.line_number)
        )

    results = db.execute(statement).all()



    # Step 3: Build nested response
    lines = []

    for quote_line, role, employee, tier, geo in results:

        employee_data = None

        if employee is not None:
            employee_data = {
                "acc_id": employee.acc_id,
                "employee_name": employee.employee_name,
            }

        lines.append({
            "id": quote_line.id,
            "line_number": quote_line.line_number,
            "role_id": role.id,
            "role_name": role.role_name,
            "tier_id": tier.id if tier else None,
            "tier_name": tier.tier_name if tier else None,
            "geo_location_id": geo.id if geo else None,
            "geo_location_name": geo.geo_name if geo else None,
            "employee": employee_data,
            "status": quote_line.status,
        })

    return {
        "id": quote.id,
        "quote_number": quote.quote_number,
        "customer_name": quote.customer_name,
        "status": quote.status,
        "created_at": quote.created_at,
        "updated_at": quote.updated_at,
        "lines": lines,
    }