
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.job_card import JobCard


def get_job_card(
    db: Session,
    job_card_id: int,
) -> JobCard | None:
    """Get a job card by ID."""

    return db.scalar(
        select(JobCard).where(
            JobCard.id == job_card_id
        )
    )


def get_job_card_by_booking(
    db: Session,
    booking_id: int,
) -> JobCard | None:
    """Get a job card using its booking ID."""

    return db.scalar(
        select(JobCard).where(
            JobCard.booking_id == booking_id
        )
    )


def get_job_cards(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    technician_id: int | None = None,
    status: str | None = None,
) -> list[JobCard]:
    """Get job cards with optional filters."""

    statement = select(JobCard).order_by(
        JobCard.id
    )

    if technician_id is not None:
        statement = statement.where(
            JobCard.technician_id == technician_id
        )

    if status is not None:
        statement = statement.where(
            JobCard.status == status
        )

    statement = statement.offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def create_job_card(
    db: Session,
    *,
    booking_id: int,
    technician_id: int,
    notes: str | None = None,
    estimate: dict | None = None,
    status: str = "PENDING",
) -> JobCard:
    """Create a job card."""

    job_card = JobCard(
        booking_id=booking_id,
        technician_id=technician_id,
        notes=notes.strip() if notes else None,
        estimate=estimate or {},
        status=status,
    )

    db.add(job_card)
    db.commit()
    db.refresh(job_card)

    return job_card


def update_job_card(
    db: Session,
    job_card: JobCard,
    *,
    technician_id: int | None = None,
    notes: str | None = None,
    estimate: dict | None = None,
    status: str | None = None,
) -> JobCard:
    """Update a job card."""

    if technician_id is not None:
        job_card.technician_id = technician_id

    if notes is not None:
        job_card.notes = notes.strip() or None

    if estimate is not None:
        job_card.estimate = estimate

    if status is not None:
        job_card.status = status

    db.commit()
    db.refresh(job_card)

    return job_card


def delete_job_card(
    db: Session,
    job_card: JobCard,
) -> None:
    """Delete a job card."""

    db.delete(job_card)
    db.commit()
