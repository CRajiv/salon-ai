
from datetime import date, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from langchain_core.tools import tool
from sqlalchemy import select

from app.booking_service import (
    BookingError,
    create_booking,
    get_available_slots as db_get_available_slots,
)
from app.config import settings
from app.database import SessionLocal
from app.models import Service, Stylist
from contextvars import ContextVar
from threading import Lock


SALON_TZ = ZoneInfo(settings.salon_timezone)

# Local CLI demo only.
# Proposals are stored in memory and disappear on restart.
booking_proposals = {}
proposal_lock = Lock()
current_session_id: ContextVar[str | None] = ContextVar(
    "salonai_session_id",
    default=None,
)

def _find_stylist(db, name: str):
    """Find a stylist by name (case-insensitive)."""
    return db.scalar(
        select(Stylist).where(
            Stylist.name.ilike(name.strip())
        )
    )


def _find_service(db, name: str):
    """Find a service by name (case-insensitive)."""
    return db.scalar(
        select(Service).where(
            Service.name.ilike(name.strip())
        )
    )


def date_from_string(value: str) -> date:
    """Convert YYYY-MM-DD text into a Python date."""
    return date.fromisoformat(value)


@tool
def get_services() -> list[dict]:
    """Get actual salon services, prices, and durations."""

    with SessionLocal() as db:
        services = db.scalars(
            select(Service).order_by(Service.id)
        ).all()

        return [
            {
                "name": service.name,
                "price": str(service.price),
                "minutes": service.duration_minutes,
            }
            for service in services
        ]


@tool
def get_stylists() -> list[dict]:
    """List salon stylists and their IDs."""

    with SessionLocal() as db:
        stylists = db.scalars(
            select(Stylist).order_by(Stylist.id)
        ).all()

        return [
            {
                "id": stylist.id,
                "name": stylist.name,
            }
            for stylist in stylists
        ]


@tool
def get_available_slots(
    stylist: str,
    service: str,
    date: str,
) -> dict:
    """Find actual available appointment times.

    Args:
        stylist: Stylist name, e.g. Emma.
        service: Service name, e.g. Women's Haircut.
        date: Appointment date in YYYY-MM-DD format.
    """

    try:
        appointment_date = date_from_string(date)

        with SessionLocal() as db:
            stylist_row = _find_stylist(db, stylist)
            service_row = _find_service(db, service)

            if stylist_row is None:
                return {
                    "error": "Stylist not found."
                }

            if service_row is None:
                return {
                    "error": "Service not found."
                }

            stylist_id = stylist_row.id
            service_id = service_row.id
            stylist_name = stylist_row.name
            service_name = service_row.name

        slots = db_get_available_slots(
            stylist_id=stylist_id,
            service_id=service_id,
            day=appointment_date,
        )

        return {
            "stylist": stylist_name,
            "service": service_name,
            "date": appointment_date.isoformat(),
            "available_times": slots,
        }

    except (ValueError, BookingError) as exc:
        return {
            "error": str(exc)
        }


@tool
def propose_booking(
    stylist: str,
    service: str,
    date: str,
    time: str,
) -> dict:
    """Propose an appointment and return a confirmation token.

    IMPORTANT:
    This tool does NOT create or reserve an appointment.

    Args:
        stylist: Stylist name, e.g. Emma.
        service: Service name, e.g. Women's Haircut.
        date: Appointment date in YYYY-MM-DD format.
        time: Appointment time in HH:MM (24-hour format).
    """

    try:
        appointment_date = date_from_string(date)

        appointment_time = datetime.strptime(
            time,
            "%H:%M",
        ).time()

        with SessionLocal() as db:
            stylist_row = _find_stylist(db, stylist)
            service_row = _find_service(db, service)

            if stylist_row is None:
                return {
                    "error": "Stylist not found."
                }

            if service_row is None:
                return {
                    "error": "Service not found."
                }

            stylist_id = stylist_row.id
            service_id = service_row.id

            stylist_name = stylist_row.name
            service_name = service_row.name
            price = str(service_row.price)

        # Verify availability before proposing a booking.
        available = db_get_available_slots(
            stylist_id=stylist_id,
            service_id=service_id,
            day=appointment_date,
        )

        normalized_time = appointment_time.strftime(
            "%H:%M"
        )

        if normalized_time not in available:
            return {
                "error": "Requested time is not available.",
                "available_times": available,
            }

        # Create a timezone-aware local datetime.
        start_local = datetime.combine(
            appointment_date,
            appointment_time,
            tzinfo=SALON_TZ,
        )

        # Generate a temporary confirmation token.
        token = uuid4().hex[:8].upper()

        # Store proposal in memory.
        # No appointment is inserted into PostgreSQL here.
        with proposal_lock:
            booking_proposals[token] = {
                "stylist_id": stylist_id,
                "service_id": service_id,
                "start_local": start_local,
                "session_id": current_session_id.get(),
            }

        return {
            "status": "awaiting_confirmation",
            "reservation_held": False,
            "message": (
                "This is a proposal only. The time slot is not reserved "
                "until confirmation succeeds."
            ),
            "stylist": stylist_name,
            "service": service_name,
            "date": appointment_date.isoformat(),
            "time": normalized_time,
            "price": price,
            "confirmation_token": token,
            "confirmation_instruction": f"/confirm {token}",
        }

    except (ValueError, BookingError) as exc:
        return {
            "error": str(exc)
        }


def confirm_booking(
    token: str,
    session_id: str | None = None,
) -> dict:
    """Confirm a booking with optional session ownership validation.

    The CLI uses session_id=None.
    The API supplies its trusted session_id.
    """

    token = token.strip().upper()

    # Validate ownership and consume the token atomically.
    with proposal_lock:
        proposal = booking_proposals.get(token)

        if proposal is None:
            return {
                "error": "Invalid or expired confirmation token."
            }

        if session_id is not None:
            if proposal.get("session_id") != session_id:
                return {
                    "error": "Confirmation token does not belong to this session."
                }

        booking_proposals.pop(token)

    try:
        appointment = create_booking(
            customer_id=1,
            stylist_id=proposal["stylist_id"],
            service_id=proposal["service_id"],
            start_local=proposal["start_local"],
        )

        return {
            "status": "confirmed",
            "appointment_id": appointment.id,
            "message": "Appointment booked successfully.",
        }

    except BookingError as exc:
        return {
            "status": "failed",
            "error": str(exc),
        }

@tool
def get_salon_policy(topic: str) -> str:
    """Get salon cancellation policy or opening hours."""

    policies = {
        "cancellation": (
            "Cancel at least 24 hours in advance."
        ),
        "opening hours": (
            "Monday-Saturday, 9 AM to 6 PM."
        ),
    }

    return policies.get(
        topic.lower(),
        "No policy information found for this topic.",
    )
