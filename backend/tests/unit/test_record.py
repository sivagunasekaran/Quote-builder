
from pathlib import Path

from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)


def test_rate_card_excel_parser():
    backend_dir = Path(__file__).resolve().parents[2]
    file_path = backend_dir / "Dummy-Accenture Rate Card 2025.xlsx"

    result = parse_rate_card_workbook(str(file_path))

    print("Total records:", result["total_records"])

    print("\nFirst 10 records:")

    for record in result["records"][:10]:
        print(record)

    print("\nWarnings:")

    for warning in result["warnings"]:
        print(warning)

    assert result["total_records"] == 414
    assert len(result["warnings"]) == 0
