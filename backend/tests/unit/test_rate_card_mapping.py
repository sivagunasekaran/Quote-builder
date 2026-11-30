
from pathlib import Path

from app.database.session import SessionLocal

from app.models.rate_card.rate_card import RateCard
from app.models.business_section.business_section import BusinessSection
from app.models.role.role import Role
from app.models.quote.geo_location import GeoLocation
from app.models.quote.tier import Tier

from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)

from app.services.rate_card.rate_card_mapping_service import (
    build_rate_card_mapping_preview,
)


def test_rate_card_mapping_preview():

    # Locate the Excel workbook in the backend directory.
    backend_dir = Path(__file__).resolve().parents[2]
    workbook_path = backend_dir / "Dummy-Accenture Rate Card 2025.xlsx"

    assert workbook_path.exists(), (
        f"Rate card workbook not found: {workbook_path}"
    )

    # Parse Excel workbook.
    parser_result = parse_rate_card_workbook(str(workbook_path))
    records = parser_result["records"]

    assert len(records) == 414, (
        f"Expected 414 records, got {len(records)}"
    )

    # Open database session.
    db = SessionLocal()

    try:
        # Build read-only mapping preview.
        result = build_rate_card_mapping_preview(
            db,
            records,
            BusinessSection=BusinessSection,
            Role=Role,
            GeoLocation=GeoLocation,
            Tier=Tier,
        )

        print("\n========== RATE CARD MAPPING PREVIEW ==========")

        print("Total Excel records:", result["total_records"])
        print("Mapped records:", result["mapped_records"])
        print("Invalid records:", result["invalid_records"])
        print("Import validation:", result["is_valid"])

        print("\n========== MISSING MASTER DATA ==========")

        for category, values in result["missing_master_data"].items():
            print(f"\n{category}:")

            for value in values:
                print("  -", value)

        print("\n========== AMBIGUOUS MASTER DATA ==========")

        for category, values in result["ambiguous_master_data"].items():
            print(f"\n{category}:")

            for value in values:
                print("  -", value)

        print("\n========== VALIDATION ERRORS ==========")

        for error in result["errors"][:10]:
            print(
                "Source row:",
                error["source_row"],
                "Errors:",
                error["errors"],
            )

        print("\n===============================================")

        # Initial preview should contain all input records
        # across mapped and invalid results.
        assert (
            result["mapped_records"] + result["invalid_records"]
            == result["total_records"]
        )

        # This is a preview test, not an import operation.
        assert db.query(RateCard).count() == 414

    finally:
        db.close()
