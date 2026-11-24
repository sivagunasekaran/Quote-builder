
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.quote.quote_line import QuoteLine
from app.models.position.position_registry import PositionRegistry


class QuoteValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("Quote validation failed")


def validate_quote_for_submission(
    db: Session,
    quote_id: int,
) -> None:

    errors = []

    # 1. Fetch all quote lines
    lines = list(
        db.scalars(
            select(QuoteLine)
            .where(QuoteLine.quote_id == quote_id)
            .order_by(QuoteLine.line_number)
        ).all()
    )

    if not lines:
        raise QuoteValidationError(
            ["Quote must contain at least one position."]
        )

    # 2. Collect ACC IDs
    position_acc_ids = [
        line.position_acc_id
        for line in lines
        if line.position_acc_id
    ]

    # 3. Fetch corresponding position registry records
    positions = {}

    if position_acc_ids:
        registry_records = db.scalars(
            select(PositionRegistry).where(
                PositionRegistry.position_acc_id.in_(
                    position_acc_ids
                )
            )
        ).all()

        positions = {
            position.position_acc_id: position
            for position in registry_records
        }

    # 4. Validate each quote line
    for line in lines:

        prefix = f"Line {line.line_number}: "

        if not line.role_id:
            errors.append(prefix + "Role is required.")

        if not line.tier_id:
            errors.append(prefix + "Tier is required.")

        if not line.geo_location_id:
            errors.append(prefix + "Geography is required.")

        if not line.start_date:
            errors.append(prefix + "Start date is required.")

        if not line.end_date:
            errors.append(prefix + "End date is required.")

        if (
            line.start_date
            and line.end_date
            and line.end_date < line.start_date
        ):
            errors.append(
                prefix + "End date cannot be before start date."
            )

        if not line.position_acc_id:
            errors.append(prefix + "ACC ID is required.")
            continue

        position = positions.get(line.position_acc_id)

        if not position:
            errors.append(
                prefix + "Position registry record not found."
            )
            continue

        if position.status not in ("PROVISIONAL", "ISSUED"):
            errors.append(
                prefix
                + f"Position {position.position_acc_id} "
                + f"has invalid status: {position.status}."
            )

    # 5. Raise all validation errors together
    if errors:
        raise QuoteValidationError(errors)
