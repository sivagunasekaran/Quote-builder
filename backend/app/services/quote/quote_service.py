from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.quote.quote import Quote

from app.services.position.position_registry_service import (
    issue_positions_for_quote,
)

from app.services.quote.quote_validation_service import (
    validate_quote_for_submission,
)

class DuplicateQuoteError(Exception):
    pass


def create_quote(
    db: Session,
    quote_number: str,
    customer_name: str | None = None,
):
    quote_number = quote_number.strip()
    customer_name = customer_name.strip() if customer_name else None

    try:
        existing_quote = db.scalar(
            select(Quote).where(
                Quote.quote_number == quote_number
            )
        )

        if existing_quote:
            raise DuplicateQuoteError(
                "A quote with this quote number already exists"
            )

        quote = Quote(
            quote_number=quote_number,
            customer_name=customer_name,
            status="DRAFT",
        )

        db.add(quote)
        db.commit()
        db.refresh(quote)

        return quote

    except IntegrityError as exc:
        db.rollback()
        raise DuplicateQuoteError(
            "A quote with this quote number already exists"
        ) from exc

    except Exception:
        db.rollback()
        raise


def get_all_quotes(db: Session):
    statement = select(Quote).order_by(Quote.id.desc())

    return list(db.scalars(statement).all())


def get_quote_by_number(db: Session, quote_number: str):
    statement = select(Quote).where(
        Quote.quote_number == quote_number
    )

    return db.scalar(statement)


def send_quote(db: Session, quote_number: str):
    try:
        # 1. Lock quote row
        quote = db.scalar(
            select(Quote)
            .where(Quote.quote_number == quote_number)
            .with_for_update()
        )

        if not quote:
            raise ValueError("Quote not found")

        # 2. Idempotency check
        if quote.status == "SENT":
            return quote

        if quote.status != "DRAFT":
            raise ValueError("Only DRAFT quotes can be sent")

        # 3. Validate quote before issuing ACC IDs
        validate_quote_for_submission(
            db=db,
            quote_id=quote.id,
        )

        # 4. Issue provisional position IDs
        issue_positions_for_quote(
            db=db,
            quote_id=quote.id,
        )

        # 5. Update quote status
        quote.status = "SENT"

        # 6. Commit everything atomically
        db.commit()
        db.refresh(quote)

        return quote

    except Exception:
        db.rollback()
        raise
