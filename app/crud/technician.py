
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.technician import Technician


def get_technician(
    db: Session,
    technician_id: int,
) -> Technician | None:
    """Get a technician by ID."""

    return db.scalar(
        select(Technician).where(
            Technician.id == technician_id
        )
    )


def get_technician_by_user_id(
    db: Session,
    user_id: int,
) -> Technician | None:
    """Get a technician using the linked user ID."""

    return db.scalar(
        select(Technician).where(
            Technician.user_id == user_id
        )
    )


def get_technicians(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    is_active: bool | None = None,
) -> list[Technician]:
    """Get technicians with optional active-status filtering."""

    statement = select(Technician).order_by(
        Technician.id
    )

    if is_active is not None:
        statement = statement.where(
            Technician.is_active == is_active
        )

    statement = statement.offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def create_technician(
    db: Session,
    *,
    user_id: int,
    specialities: list[str] | None = None,
    is_active: bool = True,
) -> Technician:
    """Create a technician profile."""

    technician = Technician(
        user_id=user_id,
        specialities=specialities or [],
        is_active=is_active,
    )

    db.add(technician)
    db.commit()
    db.refresh(technician)

    return technician


def update_technician(
    db: Session,
    technician: Technician,
    *,
    specialities: list[str] | None = None,
    is_active: bool | None = None,
) -> Technician:
    """Update a technician profile."""

    if specialities is not None:
        technician.specialities = specialities

    if is_active is not None:
        technician.is_active = is_active

    db.commit()
    db.refresh(technician)

    return technician


def delete_technician(
    db: Session,
    technician: Technician,
) -> None:
    """Delete a technician profile."""

    db.delete(technician)
    db.commit()
