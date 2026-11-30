
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.database import SessionLocal
from app.models import (
    Appointment,
    Service,
    StylistService,
    WorkingHour,
)


SALON_TZ = ZoneInfo(settings.salon_timezone)
SLOT_INTERVAL_MINUTES = 30


class BookingError(Exception):
    """Raised when an appointment cannot be booked."""


def _validate_service(db, stylist_id: int, service_id: int):
    """Verify that the stylist offers the requested service."""

    service = db.get(Service, service_id)

    if service is None:
        raise BookingError("Service not found.")

    assignment = db.get(
        StylistService,
        (stylist_id, service_id),
    )

    if assignment is None:
        raise BookingError(
            "The selected stylist does not offer this service."
        )

    return service


def _get_working_hours(db, stylist_id: int, day: date):
    """Return the stylist's working hours for the given day."""

    return db.scalar(
        select(WorkingHour).where(
            WorkingHour.stylist_id == stylist_id,
            WorkingHour.weekday == day.weekday(),
        )
    )


def _has_overlap(
    db,
    stylist_id: int,
    start_at: datetime,
    end_at: datetime,
) -> bool:
    """Check for overlapping confirmed appointments."""

    existing = db.scalar(
        select(Appointment.id)
        .where(
            Appointment.stylist_id == stylist_id,
            Appointment.status == "confirmed",
            Appointment.start_at < end_at,
            Appointment.end_at > start_at,
        )
        .limit(1)
    )

    return existing is not None


def _local_datetime(day: date, clock_time):
    """Combine a date and time in the salon's timezone."""

    return datetime.combine(
        day,
        clock_time,
        tzinfo=SALON_TZ,
    )


def _fits_working_hours(
    start_local: datetime,
    end_local: datetime,
    working_hours,
) -> bool:
    """Verify an appointment fits within one working day."""

    if working_hours is None:
        return False

    opening = _local_datetime(
        start_local.date(),
        working_hours.start_time,
    )

    closing = _local_datetime(
        start_local.date(),
        working_hours.end_time,
    )

    return opening <= start_local and end_local <= closing


def get_available_slots(
    stylist_id: int,
    service_id: int,
    day: date,
) -> list[str]:
    """
    Return available appointment start times.

    Times are returned as HH:MM in the salon's timezone.
    """

    available = []

    with SessionLocal() as db:
        service = _validate_service(
            db,
            stylist_id,
            service_id,
        )

        hours = _get_working_hours(
            db,
            stylist_id,
            day,
        )

        if hours is None:
            return []

        current = _local_datetime(
            day,
            hours.start_time,
        )

        closing = _local_datetime(
            day,
            hours.end_time,
        )

        now = datetime.now(SALON_TZ)

        while current < closing:
            end_local = current + timedelta(
                minutes=service.duration_minutes
            )

            if (
                current > now
                and _fits_working_hours(
                    current,
                    end_local,
                    hours,
                )
            ):
                start_utc = current.astimezone(timezone.utc)
                end_utc = end_local.astimezone(timezone.utc)

                if not _has_overlap(
                    db,
                    stylist_id,
                    start_utc,
                    end_utc,
                ):
                    available.append(
                        current.strftime("%H:%M")
                    )

            current += timedelta(
                minutes=SLOT_INTERVAL_MINUTES
            )

    return available


def create_booking(
    customer_id: int,
    stylist_id: int,
    service_id: int,
    start_local: datetime,
) -> Appointment:
    """
    Create a confirmed appointment.

    The PostgreSQL exclusion constraint prevents
    overlapping confirmed bookings, including
    concurrent booking attempts.
    """

    if start_local.tzinfo is None:
        raise BookingError(
            "Appointment time must include a timezone."
        )

    start_local = start_local.astimezone(SALON_TZ)

    try:
        with SessionLocal.begin() as db:
            service = _validate_service(
                db,
                stylist_id,
                service_id,
            )

            # Require 30-minute booking boundaries
            if (
                start_local.minute % SLOT_INTERVAL_MINUTES != 0
                or start_local.second != 0
                or start_local.microsecond != 0
            ):
                raise BookingError(
                    "Appointments must start on a 30-minute boundary."
                )

            if start_local <= datetime.now(SALON_TZ):
                raise BookingError(
                    "Cannot book an appointment in the past."
                )

            end_local = start_local + timedelta(
                minutes=service.duration_minutes
            )

            hours = _get_working_hours(
                db,
                stylist_id,
                start_local.date(),
            )

            if not _fits_working_hours(
                start_local,
                end_local,
                hours,
            ):
                raise BookingError(
                    "Appointment is outside the stylist's working hours."
                )

            start_utc = start_local.astimezone(timezone.utc)
            end_utc = end_local.astimezone(timezone.utc)

            if _has_overlap(
                db,
                stylist_id,
                start_utc,
                end_utc,
            ):
                raise BookingError(
                    "This appointment time is already booked."
                )

            appointment = Appointment(
                customer_id=customer_id,
                stylist_id=stylist_id,
                service_id=service_id,
                start_at=start_utc,
                end_at=end_utc,
                status="confirmed",
            )

            db.add(appointment)
            db.flush()

            appointment_id = appointment.id

    except IntegrityError as exc:
        raise BookingError(
            "Booking failed due to a conflict or invalid reference."
        ) from exc

    # Return a database-backed appointment
    with SessionLocal() as db:
        return db.get(Appointment, appointment_id)
