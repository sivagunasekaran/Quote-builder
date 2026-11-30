from pathlib import Path

from app.database.session import SessionLocal
from app.models.role.role import Role

from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)

from app.services.rate_card.master_data_sync_service import (
    preview_missing_roles,
    create_missing_roles,
)


def test_insert_missing_roles():

    backend_dir = Path(__file__).resolve().parents[2]

    workbook_path = backend_dir / "Dummy-Accenture Rate Card 2025.xlsx"

    result = parse_rate_card_workbook(str(workbook_path))
    records = result["records"]

    db = SessionLocal()

    try:
        missing_roles = preview_missing_roles(db, records)

        print("Missing roles:", len(missing_roles))

        assert len(missing_roles) == 0

        inserted_count = create_missing_roles(
            db,
            missing_roles,
        )

        print("Inserted roles:", inserted_count)

        total_roles = db.query(Role).count()

        print("Total roles after synchronization:", total_roles)

        assert inserted_count == 0
        assert total_roles == 45

    finally:
        db.close()