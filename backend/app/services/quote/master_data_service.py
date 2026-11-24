from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.quote.tier import Tier
from app.models.quote.geo_location import GeoLocation


def get_active_tiers(db: Session):
    statement = (
        select(Tier)
        .where(Tier.status == "ACTIVE")
        .order_by(Tier.id)
    )

    return list(db.scalars(statement).all())


def get_active_geo_locations(db: Session):
    statement = (
        select(GeoLocation)
        .where(GeoLocation.status == "ACTIVE")
        .order_by(GeoLocation.id)
    )

    return list(db.scalars(statement).all())