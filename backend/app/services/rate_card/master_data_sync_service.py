
from sqlalchemy.orm import Session

from app.models.role.role import Role


def normalize_name(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def preview_missing_roles(
    db: Session,
    records: list[dict],
) -> list[str]:

    existing_roles = db.query(Role).all()

    existing_names = {
        normalize_name(role.role_name)
        for role in existing_roles
    }

    excel_roles = {
        record["role_name"].strip()
        for record in records
    }

    missing_roles = sorted(
        role_name
        for role_name in excel_roles
        if normalize_name(role_name) not in existing_names
    )

    return missing_roles


def create_missing_roles(
    db: Session,
    missing_roles: list[str],
    *,
    commit: bool = True,
) -> int:
    """
    Insert missing roles without modifying existing records.

    Set commit=False when the caller must commit roles with related data.
    """

    if not missing_roles:
        return 0

    try:
        existing_roles = db.query(Role).all()

        existing_names = {
            normalize_name(role.role_name)
            for role in existing_roles
        }

        inserted_count = 0

        for role_name in missing_roles:
            normalized = normalize_name(role_name)

            if normalized in existing_names:
                continue

            db.add(
                Role(
                    role_name=role_name,
                    status="ACTIVE",
                )
            )

            existing_names.add(normalized)
            inserted_count += 1

        db.flush()
        if commit:
            db.commit()

        return inserted_count

    except Exception:
        db.rollback()
        raise
