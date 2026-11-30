
from datetime import date
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP


MONTHLY_WORKING_HOURS = {
    "Offshore": Decimal("180"),
    "Onshore": Decimal("160"),
    "Nearshore": Decimal("170"),
}


class EffortCalculationError(Exception):
    """Raised when effort calculation input is invalid."""


def calculate_effort(
    *,
    start_date: date,
    end_date: date,
    geography: str,
    convention: str,
) -> Decimal:
    """
    Calculate position effort in whole working hours.

    Conventions:
    - written: duration days / 30 * monthly hours
    - ail: inclusive days * monthly hours / 30 + 3
    - leads: duration months rounded up to 0.2 increments
    """

    if start_date is None or end_date is None:
        raise EffortCalculationError(
            "Start date and end date are required."
        )

    if end_date < start_date:
        raise EffortCalculationError(
            "End date cannot be before start date."
        )

    geography = geography.strip()
    convention = convention.strip().lower()

    monthly_hours = MONTHLY_WORKING_HOURS.get(geography)

    if monthly_hours is None:
        raise EffortCalculationError(
            f"Unsupported geography: {geography}"
        )

    # Inclusive calendar duration: counts both start and end dates.
    inclusive_days = Decimal(
        str((end_date - start_date).days + 1)
    )

    if convention == "written":
        effort = (inclusive_days / Decimal("30")) * monthly_hours

    elif convention == "ail":
        effort = (
            inclusive_days * monthly_hours / Decimal("30")
        ) + Decimal("3")

    elif convention == "leads":
        duration_months = inclusive_days / Decimal("30")

        rounded_months = (
            (duration_months / Decimal("0.2"))
            .to_integral_value(rounding=ROUND_CEILING)
            * Decimal("0.2")
        )

        effort = rounded_months * monthly_hours
    else:
        raise EffortCalculationError(
            f"Unsupported effort convention: {convention}"
        )

    return effort.quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP,
    )
