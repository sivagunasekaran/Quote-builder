
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.rate_card.rate_card import RateCard
from app.models.quote.tier import Tier
from app.schemas.rate_card.rate_card_schema import RateCardResponse
from app.services.rate_card.rate_card_retrieval_service import (
    get_rate_card,
    RateCardNotFoundError,
    RateCardConfigurationError,
    InvalidRateCardRequestError,
)


router = APIRouter()


@router.get(
    "/available",
    response_model=list[RateCardResponse],
    status_code=status.HTTP_200_OK,
)
def list_available_rate_cards(
    year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    return (
        db.query(RateCard)
        .filter(RateCard.year == year)
        .order_by(
            RateCard.business_section_id,
            RateCard.role_id,
            RateCard.geo_location_id,
            RateCard.tier_id,
        )
        .all()
    )


@router.get(
    "",
    response_model=RateCardResponse,
    status_code=status.HTTP_200_OK,
)
def retrieve_rate_card(
    business_section_id: int = Query(..., gt=0),
    role_id: int = Query(..., gt=0),
    geo_location_id: int = Query(..., gt=0),
    year: int = Query(..., ge=2000, le=2100),
    tier_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
):
    """
    Retrieve a rate card using business section, role,
    geography, tier, and year.

    If tier_id is omitted, Standard is selected automatically.
    """

    # Resolve Standard tier when the caller does not provide a tier.
    if tier_id is None:
        standard_tier = (
            db.query(Tier)
            .filter(
                Tier.tier_name == "Standard",
                Tier.status == "ACTIVE",
            )
            .one_or_none()
        )

        if standard_tier is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Active Standard tier is not configured.",
            )

        tier_id = standard_tier.id

    try:
        return get_rate_card(
            db,
            business_section_id=business_section_id,
            role_id=role_id,
            geo_location_id=geo_location_id,
            tier_id=tier_id,
            year=year,
        )

    except RateCardNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except InvalidRateCardRequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except RateCardConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
