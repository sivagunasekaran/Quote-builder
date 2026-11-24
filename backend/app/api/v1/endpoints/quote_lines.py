from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.quote.quote_line import (
    QuoteLineCreate,
    QuoteLineAssignment,
    QuoteLineResponse,
)
from app.services.quote.quote_line_service import (
    create_quote_line,
    get_quote_lines,
    update_quote_line_employee,
    QuoteNotFoundError,
    QuoteLineNotFoundError,
    InvalidQuoteLineDataError,
    DuplicateQuoteLineError,
)

from app.schemas.quote.quote_line_update import QuoteLineRoleUpdate

from app.services.quote.quote_line_service import (
    update_quote_line_role,
    delete_quote_line,
    update_quote_line_classification
)
from app.schemas.quote.quote_line_classification import QuoteLineClassificationUpdate

from app.services.position.position_registry_service import (
    EmployeePositionConfirmationRequired,
    EmployeeAlreadyAssignedError,
    PositionRegistryNotFoundError,
    confirm_employee_position_assignment,
)
from app.models.quote.quote_line import QuoteLine
from app.schemas.quote.quote_line import QuoteLinePositionConfirmation


router = APIRouter(tags=["Quote Lines"])


@router.post(
    "/quotes/{quote_number}/lines",
    response_model=QuoteLineResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_quote_line(
    quote_number: str,
    payload: QuoteLineCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_quote_line(
            db=db,
            quote_number=quote_number,
            line_number=payload.line_number,
            role_id=payload.role_id,
            employee_id=payload.employee_id,
            tier_id=payload.tier_id,
            geo_location_id=payload.geo_location_id,
            start_date = payload.start_date,
            end_date = payload.end_date

        )

    except QuoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidQuoteLineDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except DuplicateQuoteLineError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get(
    "/quotes/{quote_number}/lines",
    response_model=list[QuoteLineResponse],
)
def list_quote_lines(
    quote_number: str,
    db: Session = Depends(get_db),
):
    try:
        return get_quote_lines(db, quote_number)

    except QuoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch(
    "/quote-lines/{line_id}/role",
    response_model=QuoteLineResponse,
)
def update_line_role(
    line_id: int,
    payload: QuoteLineRoleUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_quote_line_role(
            db=db,
            line_id=line_id,
            role_id=payload.role_id,
        )

    except QuoteLineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidQuoteLineDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.delete(
    "/quote-lines/{line_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_quote_line(
    line_id: int,
    db: Session = Depends(get_db),
):
    try:
        delete_quote_line(db=db, line_id=line_id)

    except QuoteLineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidQuoteLineDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@router.patch(
    "/quotes/{quote_number}/lines/{line_id}/classification",
    response_model=QuoteLineResponse,
)
def update_line_classification(
    quote_number: str,
    line_id: int,
    payload: QuoteLineClassificationUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_quote_line_classification(
            db=db,
            quote_number=quote_number,
            line_id=line_id,
            tier_id=payload.tier_id,
            geo_location_id=payload.geo_location_id,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )

    except QuoteNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except QuoteLineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidQuoteLineDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@router.patch(
    "/quote-lines/{line_id}/employee",
    response_model=QuoteLineResponse,
)
def assign_quote_line_employee(
    line_id: int,
    payload: QuoteLineAssignment,
    db: Session = Depends(get_db),
):
    try:
        return update_quote_line_employee(
            db=db,
            line_id=line_id,
            employee_id=payload.employee_id,
        )

    except EmployeePositionConfirmationRequired as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Employee already has a different position. Manual confirmation required.",
                "employee_id": exc.employee_id,
                "existing_position_acc_id": exc.existing_acc_id,
                "target_position_acc_id": exc.target_acc_id,
                "quote_line_id": exc.quote_line_id,
            },
        )

    except EmployeeAlreadyAssignedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    except (QuoteLineNotFoundError, QuoteNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except InvalidQuoteLineDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post(
    "/quote-lines/{line_id}/confirm-position",
    response_model=QuoteLineResponse,
)
def confirm_quote_line_position(
    line_id: int,
    payload: QuoteLinePositionConfirmation,
    db: Session = Depends(get_db),
):
    try:
        confirm_employee_position_assignment(
            db=db,
            quote_line_id=line_id,
            employee_id=payload.employee_id,
            existing_position_acc_id=payload.existing_position_acc_id,
            target_position_acc_id=payload.target_position_acc_id,
        )

        db.commit()

        line = db.get(QuoteLine, line_id)
        return line

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc))

    except Exception:
        db.rollback()
        raise