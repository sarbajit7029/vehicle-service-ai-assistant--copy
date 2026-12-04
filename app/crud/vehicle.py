
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.vehicle import Vehicle


def get_vehicle(
    db: Session,
    vehicle_id: int,
) -> Vehicle | None:
    """Get a vehicle by ID."""

    return db.scalar(
        select(Vehicle).where(
            Vehicle.id == vehicle_id
        )
    )


def get_vehicle_by_registration(
    db: Session,
    registration_no: str,
) -> Vehicle | None:
    """Get a vehicle using its registration number."""

    registration_no = registration_no.strip().upper()

    return db.scalar(
        select(Vehicle).where(
            Vehicle.registration_no == registration_no
        )
    )


def get_vehicles(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    customer_id: int | None = None,
) -> list[Vehicle]:
    """Get vehicles with optional customer filtering."""

    statement = select(Vehicle).order_by(
        Vehicle.id
    )

    if customer_id is not None:
        statement = statement.where(
            Vehicle.customer_id == customer_id
        )

    statement = statement.offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def create_vehicle(
    db: Session,
    *,
    customer_id: int,
    registration_no: str,
    make: str,
    model: str,
    year: int,
    details: dict | None = None,
) -> Vehicle:
    """Create a new vehicle."""

    vehicle = Vehicle(
        customer_id=customer_id,
        registration_no=registration_no.strip().upper(),
        make=make.strip(),
        model=model.strip(),
        year=year,
        details=details or {},
    )

    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)

    return vehicle


def update_vehicle(
    db: Session,
    vehicle: Vehicle,
    *,
    registration_no: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: int | None = None,
    details: dict | None = None,
) -> Vehicle:
    """Update vehicle information."""

    if registration_no is not None:
        vehicle.registration_no = registration_no.strip().upper()

    if make is not None:
        vehicle.make = make.strip()

    if model is not None:
        vehicle.model = model.strip()

    if year is not None:
        vehicle.year = year

    if details is not None:
        vehicle.details = details

    db.commit()
    db.refresh(vehicle)

    return vehicle


def delete_vehicle(
    db: Session,
    vehicle: Vehicle,
) -> None:
    """Delete a vehicle."""

    db.delete(vehicle)
    db.commit()
