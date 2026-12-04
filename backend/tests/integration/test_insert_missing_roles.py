from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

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
    expected_roles = sorted(
        {record["role_name"].strip() for record in records}
    )

    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_name VARCHAR(100) NOT NULL UNIQUE,
                    description VARCHAR(255),
                    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )
    db = session_factory()

    try:
        missing_roles = preview_missing_roles(db, records)

        assert missing_roles == expected_roles

        inserted_count = create_missing_roles(
            db,
            missing_roles,
        )

        assert inserted_count == len(expected_roles)
        assert db.query(Role).count() == len(expected_roles)
        assert preview_missing_roles(db, records) == []
        assert create_missing_roles(db, expected_roles) == 0
        assert db.query(Role).count() == len(expected_roles)

    finally:
        db.close()
        engine.dispose()