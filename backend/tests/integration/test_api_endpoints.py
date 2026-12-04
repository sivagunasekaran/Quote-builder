from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database.session import SessionLocal
from app.main import app
from app.models.business_section.business_section import BusinessSection
from app.models.quote.geo_location import GeoLocation
from app.models.quote.quote import Quote
from app.models.quote.quote_line import QuoteLine
from app.models.quote.tier import Tier
from app.models.rate_card.rate_card import RateCard
from app.models.role.role import Role


client = TestClient(app)


def test_rate_card_api_lists_year_and_defaults_standard_tier():
    db = SessionLocal()
    try:
        expected = (
            db.query(RateCard)
            .join(BusinessSection)
            .join(Role)
            .join(GeoLocation)
            .join(Tier)
            .filter(
                RateCard.year == 2025,
                BusinessSection.section_name == "Management Consulting",
                Role.role_name == "Analyst",
                GeoLocation.geo_name == "Offshore",
                Tier.tier_name == "Standard",
            )
            .one()
        )
    finally:
        db.close()

    available = client.get(
        "/api/v1/rate-cards/available",
        params={"year": 2025},
    )
    assert available.status_code == 200
    available_cards = available.json()
    assert len(available_cards) == 138
    assert all(card["year"] == 2025 for card in available_cards)

    default_tier = client.get(
        "/api/v1/rate-cards",
        params={
            "business_section_id": expected.business_section_id,
            "role_id": expected.role_id,
            "geo_location_id": expected.geo_location_id,
            "year": expected.year,
        },
    )
    assert default_tier.status_code == 200
    assert default_tier.json()["id"] == expected.id
    assert default_tier.json()["tier_id"] == expected.tier_id


def test_quote_line_missing_rate_is_reported_as_validation_error():
    db = SessionLocal()
    try:
        role = db.scalar(select(Role).where(Role.role_name == "Analyst"))
        section = db.scalar(
            select(BusinessSection).where(
                BusinessSection.section_name == "Application Delivery"
            )
        )
        geography = db.scalar(
            select(GeoLocation).where(GeoLocation.geo_name == "Onshore")
        )
        standard_tier = db.scalar(
            select(Tier).where(Tier.tier_name == "Standard")
        )
        assert role is not None
        assert section is not None
        assert geography is not None
        assert standard_tier is not None
        missing_rate = (
            db.query(RateCard)
            .filter(
                RateCard.year == 2025,
                RateCard.business_section_id == section.id,
                RateCard.role_id == role.id,
                RateCard.geo_location_id == geography.id,
                RateCard.tier_id == standard_tier.id,
            )
            .first()
        )
        assert missing_rate is None
    finally:
        db.close()

    quote_number = f"API-TEST-{uuid4().hex[:12]}"
    try:
        created = client.post(
            "/api/v1/quotes/",
            json={
                "quote_number": quote_number,
                "start_date": "2026-01-01",
                "end_date": "2026-03-31",
                "year": 2026,
                "rate_card_year": 2025,
            },
        )
        assert created.status_code == 201

        response = client.post(
            f"/api/v1/quotes/{quote_number}/lines",
            json={
                "line_number": 1,
                "role_id": role.id,
                "business_section_id": section.id,
                "geo_location_id": geography.id,
                "tier_id": standard_tier.id,
                "start_date": "2026-01-01",
                "end_date": "2026-03-31",
            },
        )
        assert response.status_code == 422
        assert "No rate card found" in response.json()["detail"]
    finally:
        db = SessionLocal()
        try:
            quote = db.scalar(
                select(Quote).where(Quote.quote_number == quote_number)
            )
            if quote is not None:
                assert (
                    db.query(QuoteLine)
                    .filter(QuoteLine.quote_id == quote.id)
                    .count()
                    == 0
                )
                db.delete(quote)
                db.commit()
        finally:
            db.close()
