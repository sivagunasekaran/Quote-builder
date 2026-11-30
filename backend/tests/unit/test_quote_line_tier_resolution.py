
import pytest
from unittest.mock import MagicMock

from app.services.quote.quote_line_service import (
    _resolve_quote_line_tier,
    InvalidQuoteLineDataError,
)


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture
def standard_tier():
    return MagicMock(id=1, tier_name="Standard", status="ACTIVE")


@pytest.fixture
def premium_tier():
    return MagicMock(id=2, tier_name="Premium", status="ACTIVE")


@pytest.fixture
def application_delivery():
    return MagicMock(
        id=1,
        section_name="Application Delivery",
        supports_tiers=True,
        status="ACTIVE",
    )


@pytest.fixture
def systems_integration():
    return MagicMock(
        id=2,
        section_name="Systems Integration Delivery",
        supports_tiers=False,
        status="ACTIVE",
    )


@pytest.fixture
def management_consulting():
    return MagicMock(
        id=3,
        section_name="Management Consulting",
        supports_tiers=False,
        status="ACTIVE",
    )


def test_application_delivery_standard(
    db, application_delivery, standard_tier
):
    db.scalar.return_value = standard_tier

    result = _resolve_quote_line_tier(
        db, application_delivery, tier_id=1
    )

    assert result.id == 1


def test_application_delivery_premium(
    db, application_delivery, premium_tier
):
    db.scalar.return_value = premium_tier

    result = _resolve_quote_line_tier(
        db, application_delivery, tier_id=2
    )

    assert result.id == 2


def test_application_delivery_requires_tier(
    db, application_delivery
):
    with pytest.raises(InvalidQuoteLineDataError):
        _resolve_quote_line_tier(
            db, application_delivery, tier_id=None
        )


def test_systems_integration_defaults_to_standard(
    db, systems_integration, standard_tier
):
    db.scalar.return_value = standard_tier

    result = _resolve_quote_line_tier(
        db, systems_integration, tier_id=None
    )

    assert result.id == 1


def test_management_consulting_defaults_to_standard(
    db, management_consulting, standard_tier
):
    db.scalar.return_value = standard_tier

    result = _resolve_quote_line_tier(
        db, management_consulting, tier_id=None
    )

    assert result.id == 1


def test_tierless_section_rejects_premium(
    db, systems_integration, premium_tier, standard_tier
):
    db.scalar.side_effect = [standard_tier, premium_tier]

    with pytest.raises(InvalidQuoteLineDataError):
        _resolve_quote_line_tier(
            db, systems_integration, tier_id=2
        )
