from pathlib import Path

from app.database.session import SessionLocal
from app.models.business_section.business_section import BusinessSection
from app.models.role.role import Role
from app.models.quote.geo_location import GeoLocation
from app.models.quote.tier import Tier
from app.models.rate_card.rate_card import RateCard

from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)

from app.services.rate_card.rate_card_mapping_service import (
    build_rate_card_mapping_preview,
)

from app.services.rate_card.rate_card_import_service import (
    create_rate_cards,
)


def main():

    backend_dir = Path(__file__).resolve().parents[1]

    workbook_path = (
        backend_dir / "Dummy-Accenture Rate Card 2025.xlsx"
    )

    if not workbook_path.exists():
        raise FileNotFoundError(workbook_path)

    parser_result = parse_rate_card_workbook(str(workbook_path))
    records = parser_result["records"]

    if len(records) != 414:
        raise ValueError(
            f"Expected 414 records, got {len(records)}"
        )

    db = SessionLocal()

    try:
        preview = build_rate_card_mapping_preview(
            db,
            records,
            BusinessSection=BusinessSection,
            Role=Role,
            GeoLocation=GeoLocation,
            Tier=Tier,
        )

        print("Total records:", preview["total_records"])
        print("Mapped records:", preview["mapped_records"])
        print("Invalid records:", preview["invalid_records"])

        if not preview["is_valid"]:
            raise ValueError(
                "Rate-card mapping validation failed. "
                "Import cancelled."
            )

        # Confirm database is empty for this initial import.
        existing_count = db.query(RateCard).count()

        if existing_count != 0:
            raise ValueError(
                f"Expected an empty rate_cards table, "
                f"found {existing_count} records. "
                "Review existing data before importing."
            )

        result = create_rate_cards(
            db,
            preview["mapped_data"],
        )

        print("\nIMPORT RESULT")
        print(result)

        final_count = db.query(RateCard).count()

        print("Final rate-card count:", final_count)

        if final_count != 414:
            raise RuntimeError(
                f"Expected 414 records, found {final_count}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()