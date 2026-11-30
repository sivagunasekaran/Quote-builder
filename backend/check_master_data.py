
from app.database.session import SessionLocal

from app.models.role.role import Role
from app.models.business_section.business_section import BusinessSection
from app.models.quote.geo_location import GeoLocation

db = SessionLocal()

try:
    print("\nACTIVE ROLES:")
    for item in db.query(Role).filter(Role.status == "ACTIVE").all():
        print(item.id, item.role_name)
        print("\nACTIVE BUSINESS SECTIONS:")
    for item in db.query(BusinessSection).filter(
        BusinessSection.status == "ACTIVE"
    ).all():
        print(item.id, item.section_name)

    print("\nACTIVE GEO LOCATIONS:")
    for item in db.query(GeoLocation).filter(
        GeoLocation.status == "ACTIVE"
    ).all():
        print(item.id, item.geo_name)

finally:
    db.close()
