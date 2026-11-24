
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.role.role import RoleCreate, RoleResponse
from app.services.role.role_service import (
    create_role,
    get_all_roles,
    DuplicateRoleError,
)


router = APIRouter(
    prefix="/roles",
    tags=["Roles"]
)


@router.post(
    "/",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_role(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_role(
            db=db,
            role_name=role_data.role_name,
            description=role_data.description,
        )

    except DuplicateRoleError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=list[RoleResponse],
)
def list_roles(
    db: Session = Depends(get_db),
):
    return get_all_roles(db)
