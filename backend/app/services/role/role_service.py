
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.role.role import Role


class DuplicateRoleError(Exception):
    pass


def create_role(
    db: Session,
    role_name: str,
    description: str | None = None,
):
    role_name = role_name.strip()

    try:
        existing = db.scalar(
            select(Role).where(
                Role.role_name == role_name
            )
        )

        if existing:
            raise DuplicateRoleError("Role already exists")

        role = Role(
            role_name=role_name,
            description=description,
            status="ACTIVE"
        )

        db.add(role)
        db.commit()
        db.refresh(role)

        return role

    except IntegrityError as exc:
        db.rollback()
        raise DuplicateRoleError("Role already exists") from exc

    except Exception:
        db.rollback()
        raise


def get_all_roles(db: Session):
    statement = (
        select(Role)
        .where(Role.status == "ACTIVE")
        .order_by(Role.id)
    )

    return list(db.scalars(statement).all())
