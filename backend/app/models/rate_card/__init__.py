
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook


WORKSHEET_NAME = "Global Rate Card Dummy"

# Each section has its own row range and tier structure.
SECTIONS = {
    "Application Delivery": {
        "start_row": 4,
        "end_row": 34,
        "has_tiers": True,
    },
    "Systems Integration Delivery": {
        "start_row": 40,
        "end_row": 46,
        "has_tiers": False,
    },
    "Management Consulting": {
        "start_row": 52,
        "end_row": 58,
        "has_tiers": False,
    },
}

# Column numbers are 1-based.
YEAR_BLOCKS = {
    2023: {
        "role_col": 1,
        "geographies": {
            "India": {"standard": 2, "premium": 3},
            "US": {"standard": 4, "premium": 5},
            "Mexico": {"standard": 6, "premium": 7},
        },
        "escalation": {},
    },
    2024: {
        "role_col": 9,
        "geographies": {
            "India": {"standard": 10, "premium": 11},
            "US": {"standard": 12, "premium": 13},
            "Mexico": {"standard": 14, "premium": 15},
        },
        "escalation": {
            "India": Decimal("6.00"),
            "US": Decimal("4.00"),
            "Mexico": Decimal("5.70"),
        },
    },
    2025: {
        "role_col": 17,
        "geographies": {
            "India": {"standard": 18, "premium": 19},
            "US": {"standard": 20, "premium": 21},
            "Mexico": {"standard": 22, "premium": 23},
        },
        "escalation": {
            "India": Decimal("1.00"),
            "US": Decimal("1.00"),
            "Mexico": Decimal("1.00"),
        },
    },
}

GEOGRAPHY_MAPPING = {
    "India": "Offshore",
    "US": "Onshore",
    "Mexico": "Nearshore",
}


def parse_rate(value):
    """Convert a valid Excel rate into Decimal."""

    if value is None:
        return None

    if isinstance(value, str):
        value = value.strip()

        if not value or value.lower() in ("n/a", "na", "-"):
            return None

    try:
        rate = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid rate value: {value}")

    if not rate.is_finite() or rate <= 0:
        raise ValueError(f"Rate must be positive: {value}")

    return rate


def parse_rate_card_workbook(file_path: str):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Rate card workbook not found: {path}"
        )

    # data_only=True reads cached results of Excel formulas.
    workbook = load_workbook(
        filename=path,
        data_only=True,
        read_only=True,
    )

    if WORKSHEET_NAME not in workbook.sheetnames:
        raise ValueError(
            f"Worksheet '{WORKSHEET_NAME}' not found."
        )

    sheet = workbook[WORKSHEET_NAME]

    records = []
    warnings = []

    for section_name, section in SECTIONS.items():

        for year, year_config in YEAR_BLOCKS.items():

            role_col = year_config["role_col"]

            for row_number in range(
                section["start_row"],
                section["end_row"] + 1,
            ):

                role_value = sheet.cell(
                    row=row_number,
                    column=role_col,
                ).value

                if not role_value:
                    continue

                role_name = str(role_value).strip()

                for geography, columns in (
                    year_config["geographies"].items()
                ):

                    tiers = (
                        ["standard", "premium"]
                        if section["has_tiers"]
                        else ["standard"]
                    )

                    for tier_name in tiers:

                        column_number = columns[tier_name]

                        raw_rate = sheet.cell(
                            row=row_number,
                            column=column_number,
                        ).value

                        try:
                            bill_rate = parse_rate(raw_rate)
                        except ValueError as exc:
                            warnings.append(
                                f"{section_name}, {role_name}, "
                                f"{geography}, {year}: {exc}"
                            )
                            continue

                        # Blank and n/a combinations are unavailable.
                        if bill_rate is None:
                            continue

                        record = {
                            "business_section": section_name,
                            "role_name": role_name,
                            "geography": geography,
                            "application_geography": (
                                GEOGRAPHY_MAPPING[geography]
                            ),
                            "tier_name": (
                                tier_name.title()
                                if section["has_tiers"]
                                else None
                            ),
                            "year": year,
                            "bill_rate": bill_rate,
                            "currency": "USD",
                            "escalation_percentage": (
                                year_config["escalation"].get(
                                    geography
                                )
                            ),
                            "source_sheet": WORKSHEET_NAME,
                            "source_year": year,
                            "source_row": row_number,
                        }

                        records.append(record)

    workbook.close()

    return {
        "records": records,
        "warnings": warnings,
        "total_records": len(records),
    }
