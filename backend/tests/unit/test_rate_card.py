from app.services.rate_card.excel_parser import (
    parse_rate_card_workbook,
)

WORKBOOK_PATH = "Dummy-Accenture Rate Card 2025.xlsx"

result = parse_rate_card_workbook(WORKBOOK_PATH)

records = result["records"]

# Extract unique business section + role combinations
unique_roles = sorted({
    (
        record["business_section"],
        record["role_name"].strip()
    )
    for record in records
})

print("\nBUSINESS SECTION AND ROLE MAPPINGS")
print("=" * 60)

for section, role in unique_roles:
    print(f"{section:35} | {role}")

print("\nTotal unique section-role combinations:", len(unique_roles))

# Count distinct role names globally
distinct_role_names = sorted({
    role for _, role in unique_roles
})

print("Total distinct role names:", len(distinct_role_names))