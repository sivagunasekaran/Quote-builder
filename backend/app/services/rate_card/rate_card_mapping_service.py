
from collections import defaultdict
from decimal import Decimal


GEOGRAPHY_MAPPING = {
    "India": "Offshore",
    "US": "Onshore",
    "Mexico": "Nearshore",
}


def normalize_name(value: str) -> str:
    """Normalize names for case-insensitive matching."""
    return " ".join(value.strip().casefold().split())


def build_rate_card_mapping_preview(
    db,
    records: list[dict],
    *,
    BusinessSection,
    Role,
    GeoLocation,
    Tier,
) -> dict:
    """
    Build a read-only mapping preview for parsed Excel rate records.

    Business rules:
    - Explicit Standard/Premium tiers are mapped normally.
    - Records without a tier automatically receive Standard.
    - Every mapped record must have a valid tier_id.
    - No database records are inserted or updated.
    """

    # 1. Load active master records.
    sections = db.query(BusinessSection).filter(
        BusinessSection.status == "ACTIVE"
    ).all()

    roles = db.query(Role).filter(
        Role.status == "ACTIVE"
    ).all()

    geographies = db.query(GeoLocation).filter(
        GeoLocation.status == "ACTIVE"
    ).all()

    tiers = db.query(Tier).filter(
        Tier.status == "ACTIVE"
    ).all()

    # 2. Build normalized indexes.
    def build_index(items, field_name):
        index = defaultdict(list)

        for item in items:
            name = getattr(item, field_name)
            index[normalize_name(name)].append(item)

        return index

    section_index = build_index(sections, "section_name")
    role_index = build_index(roles, "role_name")
    geography_index = build_index(geographies, "geo_name")
    tier_index = build_index(tiers, "tier_name")

    # 3. Resolve the active Standard tier.
    standard_tier_matches = tier_index.get(
        normalize_name("Standard"), []
    )

    if len(standard_tier_matches) != 1:
        raise ValueError(
            "Exactly one active Standard tier must exist. "
            f"Found: {len(standard_tier_matches)}"
        )

    standard_tier = standard_tier_matches[0]

    missing = {
        "business_sections": set(),
        "roles": set(),
        "geographies": set(),
        "tiers": set(),
    }

    ambiguous = {
        "business_sections": set(),
        "roles": set(),
        "geographies": set(),
        "tiers": set(),
    }

    mapped_records = []
    invalid_records = []
    seen_rate_keys = {}

    # 4. Map every Excel record.
    for row_number, record in enumerate(records, start=1):
        errors = []

        section_name = record["business_section"].strip()
        role_name = record["role_name"].strip()
        geography_name = record["application_geography"].strip()

        tier_name = record.get("tier_name")

        # Resolve business section, role and geography.
        section_matches = section_index.get(
            normalize_name(section_name), []
        )

        role_matches = role_index.get(
            normalize_name(role_name), []
        )

        geography_matches = geography_index.get(
            normalize_name(geography_name), []
        )

        # Explicit tier matching.
        tier_matches = []

        if tier_name and tier_name.strip():
            tier_matches = tier_index.get(
                normalize_name(tier_name), []
            )

        # Business section.
        section = None

        if len(section_matches) == 1:
            section = section_matches[0]

        elif not section_matches:
            missing["business_sections"].add(section_name)
            errors.append(
                f"Missing business section: {section_name}"
            )

        else:
            ambiguous["business_sections"].add(section_name)
            errors.append(
                f"Ambiguous business section: {section_name}"
            )

        # Role.
        role = None

        if len(role_matches) == 1:
            role = role_matches[0]

        elif not role_matches:
            missing["roles"].add(role_name)
            errors.append(f"Missing role: {role_name}")

        else:
            ambiguous["roles"].add(role_name)
            errors.append(f"Ambiguous role: {role_name}")

        # Geography.
        geography = None

        if len(geography_matches) == 1:
            geography = geography_matches[0]

        elif not geography_matches:
            missing["geographies"].add(geography_name)
            errors.append(
                f"Missing geography: {geography_name}"
            )

        else:
            ambiguous["geographies"].add(geography_name)
            errors.append(
                f"Ambiguous geography: {geography_name}"
            )

        # Tier.
        # Missing or empty tier automatically becomes Standard.
        tier = None

        if tier_name and tier_name.strip():

            if len(tier_matches) == 1:
                tier = tier_matches[0]

            elif not tier_matches:
                missing["tiers"].add(tier_name)
                errors.append(f"Missing tier: {tier_name}")

            else:
                ambiguous["tiers"].add(tier_name)
                errors.append(f"Ambiguous tier: {tier_name}")

        else:
            tier = standard_tier

        # Skip invalid records.
        if errors:
            invalid_records.append({
                "source_row": record.get("source_row"),
                "record": record,
                "errors": errors,
            })
            continue

        # Every mapped record now has a tier.
        tier_key = tier.tier_name

        rate_key = (
            section.id,
            role.id,
            geography.id,
            tier_key,
            record["year"],
        )

        # Detect duplicate combinations inside Excel.
        if rate_key in seen_rate_keys:
            invalid_records.append({
                "source_row": record.get("source_row"),
                "record": record,
                "errors": [
                    "Duplicate rate-card combination. "
                    f"First source row: {seen_rate_keys[rate_key]}"
                ],
            })
            continue

        seen_rate_keys[rate_key] = record.get("source_row")

        # Add mapped record.
        mapped_records.append({
            "business_section_id": section.id,
            "role_id": role.id,
            "geo_location_id": geography.id,
            "tier_id": tier.id,
            "tier_key": tier_key,
            "year": record["year"],
            "bill_rate": Decimal(str(record["bill_rate"])),
            "currency": record["currency"],
            "escalation_percentage": record.get(
                "escalation_percentage"
            ),
            "source_sheet": record["source_sheet"],
            "source_year": record["source_year"],
            "source_row": record["source_row"],
        })

    # 5. Build preview result.
    return {
        "total_records": len(records),
        "mapped_records": len(mapped_records),
        "invalid_records": len(invalid_records),
        "is_valid": (
            len(records) > 0
            and len(invalid_records) == 0
        ),
        "missing_master_data": {
            key: sorted(values)
            for key, values in missing.items()
        },
        "ambiguous_master_data": {
            key: sorted(values)
            for key, values in ambiguous.items()
        },
        "mapped_data": mapped_records,
        "errors": invalid_records,
    }
