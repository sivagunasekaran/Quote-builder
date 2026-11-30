
from datetime import date
from decimal import Decimal

import pytest

from app.services.quote.effort_calculation_service import (
    calculate_effort,
    EffortCalculationError,
)


def test_written_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
        geography="Offshore",
        convention="written",
    )

    assert result == Decimal("540")


def test_ail_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
        geography="Offshore",
        convention="ail",
    )

    assert result == Decimal("543")


def test_leads_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
        geography="Offshore",
        convention="leads",
    )

    assert result == Decimal("540")


def test_onshore_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
        geography="Onshore",
        convention="written",
    )

    assert result == Decimal("480")


def test_invalid_date_range():
    with pytest.raises(EffortCalculationError):
        calculate_effort(
            start_date=date(2026, 3, 31),
            end_date=date(2026, 1, 1),
            geography="Offshore",
            convention="written",
        )


def test_invalid_geography():
    with pytest.raises(EffortCalculationError):
        calculate_effort(
            start_date=date(2026, 1, 1),
            end_date=date(2026, 3, 31),
            geography="Unknown",
            convention="written",
        )


def test_invalid_convention():
    with pytest.raises(EffortCalculationError):
        calculate_effort(
            start_date=date(2026, 1, 1),
            end_date=date(2026, 3, 31),
            geography="Offshore",
            convention="unknown",
        )


def test_same_day_written_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 1),
        geography="Offshore",
        convention="written",
    )
    assert result == Decimal("6")


def test_same_day_ail_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 1),
        geography="Offshore",
        convention="ail",
    )
    assert result == Decimal("9")


def test_same_day_leads_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 1),
        geography="Offshore",
        convention="leads",
    )
    assert result == Decimal("36")


def test_month_end_written_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 31),
        end_date=date(2026, 2, 28),
        geography="Offshore",
        convention="written",
    )
    assert result == Decimal("174")


def test_month_end_ail_effort():
    result = calculate_effort(
        start_date=date(2026, 1, 31),
        end_date=date(2026, 2, 28),
        geography="Offshore",
        convention="ail",
    )
    assert result == Decimal("177")


def test_leap_year_written_effort():
    result = calculate_effort(
        start_date=date(2028, 2, 1),
        end_date=date(2028, 2, 29),
        geography="Offshore",
        convention="written",
    )
    assert result == Decimal("174")


def test_leap_year_ail_effort():
    result = calculate_effort(
        start_date=date(2028, 2, 1),
        end_date=date(2028, 2, 29),
        geography="Offshore",
        convention="ail",
    )
    assert result == Decimal("177")
