
from app.database.session import SessionLocal

from app.models.quote.tier import Tier
from app.models.rate_card.rate_card import RateCard

db = SessionLocal()

try:
    print("\nTIER MODEL COLUMNS:")
    print(list(Tier.__table__.columns.keys()))

    print("\nACTIVE TIERS:")
    for item in db.query(Tier).limit(20).all():
        print({
            column.name: getattr(item, column.name)
            for column in Tier.__table__.columns
        })

    print("\nRATE CARD MODEL COLUMNS:")
    print(list(RateCard.__table__.columns.keys()))

    print("\nSAMPLE RATE CARD RECORDS:")
    for item in db.query(RateCard).limit(10).all():
        print({
            column.name: getattr(item, column.name)
            for column in RateCard.__table__.columns
        })

finally:
    db.close()
