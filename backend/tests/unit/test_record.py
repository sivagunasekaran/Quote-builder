
from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)


def test_rate_card_excel_parser():

    file_path = (
        r"C:\Users\siva.gunasekaran\OneDrive - Accenture"
        r"\Desktop\empower-quote-builder"
        r"\backend\Dummy-Accenture Rate Card 2025.xlsx"
    )

    result = parse_rate_card_workbook(file_path)

    print("Total records:", result["total_records"])

    print("\nFirst 10 records:")

    for record in result["records"][:10]:
        print(record)

    print("\nWarnings:")

    for warning in result["warnings"]:
        print(warning)

    assert result["total_records"] == 414
    assert len(result["warnings"]) == 0
