
from collections import defaultdict
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.rate_card.rate_card import RateCard


class RateCardImportError(Exception):
    """Raised when a rate-card import cannot be completed."""


def create_rate_cards(
    db: Session,
    mapped_records: list[dict],
) -> dict:
    """
    Import validated rate-card records atomically.

    Existing records are never overwritten.
    If any error occurs, the complete transaction is rolled back.
    """

    if not mapped_records:
        raise RateCardImportError("No rate-card records supplied.")

    try:
        # 1. Validate input and detect duplicate combinations.
        input_keys = set()
        records_to_insert = []

        for record in mapped_records:
            key = (
                record["business_section_id"],
                record["role_id"],
                record["geo_location_id"],
                record["tier_key"],
                record["year"],
            )

            if key in input_keys:
                raise RateCardImportError(
                    f"Duplicate rate-card combination: {key}"
                )

            input_keys.add(key)

            bill_rate = Decimal(str(record["bill_rate"]))

            if not bill_rate.is_finite() or bill_rate <= 0:
                raise RateCardImportError(
                    f"Invalid bill rate at source row "
                    f"{record.get('source_row')}: {bill_rate}"
                )

            currency = record["currency"].strip().upper()

            if len(currency) != 3:
                raise RateCardImportError(
                    f"Invalid currency at source row "
                    f"{record.get('source_row')}"
                )

            records_to_insert.append({
                "business_section_id": record["business_section_id"],
                "role_id": record["role_id"],
                "geo_location_id": record["geo_location_id"],
                "tier_id": record["tier_id"],
                "tier_key": record["tier_key"],
                "year": record["year"],
                "bill_rate": bill_rate,
                "currency": currency,
                "escalation_percentage": record[
                    "escalation_percentage"
                ],
                "source_sheet": record["source_sheet"],
                "source_year": record["source_year"],
            })

        # 2. Find existing records in the relevant master-data scope.
        existing_rows = (
            db.query(RateCard)
            .filter(
                RateCard.year.in_({
                    record["year"] for record in records_to_insert
                }),
                RateCard.business_section_id.in_({
                    record["business_section_id"]
                    for record in records_to_insert
                }),
                RateCard.role_id.in_({
                    record["role_id"] for record in records_to_insert
                }),
                RateCard.geo_location_id.in_({
                    record["geo_location_id"]
                    for record in records_to_insert
                }),
            )
            .all()
        )

        existing_keys = {
            (
                row.business_section_id,
                row.role_id,
                row.geo_location_id,
                row.tier_key,
                row.year,
            )
            for row in existing_rows
        }

        conflicts = input_keys.intersection(existing_keys)

        if conflicts:
            raise RateCardImportError(
                f"{len(conflicts)} rate-card combinations "
                "already exist. Import cancelled; existing "
                "records were not modified."
            )

        # 3. Construct ORM objects.
        rate_cards = [
            RateCard(**record)
            for record in records_to_insert
        ]

        # 4. Insert and flush inside the transaction.
        db.add_all(rate_cards)
        db.flush()

        inserted_count = len(rate_cards)

        # 5. Commit only after all inserts succeed.
        db.commit()

        return {
            "success": True,
            "inserted_count": inserted_count,
            "message": "Rate cards imported successfully.",
        }

    except IntegrityError as exc:
        db.rollback()

        raise RateCardImportError(
            "Database constraint violation. "
            "The import was rolled back."
        ) from exc

    except Exception:
        db.rollback()
        raise
