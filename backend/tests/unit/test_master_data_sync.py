
from pathlib import Path

from app.database.session import SessionLocal
from app.models.role.role import Role

from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)

from app.services.rate_card.master_data_sync_service import (
    preview_missing_roles,
)


def test_role_master_data_sync():

    backend_dir = Path(__file__).resolve().parents[2]

    workbook_path = (
        backend_dir / "Dummy-Accenture Rate Card 2025.xlsx"
    )

    result = parse_rate_card_workbook(str(workbook_path))
    records = result["records"]

    db = SessionLocal()

    try:
        initial_role_count = db.query(Role).count()

        missing_roles = preview_missing_roles(db, records)

        final_role_count = db.query(Role).count()

        print("\nMISSING ROLES:", len(missing_roles))

        for role in missing_roles:
            print("-", role)

        # Preview should not modify the database.
        assert final_role_count == initial_role_count

        # All workbook roles should already exist.
        assert len(missing_roles) == 0

    finally:
        db.close()
