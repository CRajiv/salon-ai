
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.booking_service import (
    BookingError,
    create_booking,
    get_available_slots,
)


SALON_TZ = ZoneInfo("America/New_York")


def next_saturday():
    today = datetime.now(SALON_TZ).date()
    days_ahead = (5 - today.weekday()) % 7 or 7
    return today + timedelta(days=days_ahead)


def test_availability_returns_slots(db_session):
    day = next_saturday()

    slots = get_available_slots(
        stylist_id=db_session["stylist_id"],
        service_id=db_session["service_id"],
        day=day,
    )

    assert "09:00" in slots
    assert "17:00" in slots
    assert "17:30" not in slots
    assert len(slots) == 17


def test_booking_removes_overlapping_slots(db_session):
    day = next_saturday()

    start_local = datetime.combine(
        day,
        time(9, 0),
        tzinfo=SALON_TZ,
    )

    appointment = create_booking(
        customer_id=db_session["customer_id"],
        stylist_id=db_session["stylist_id"],
        service_id=db_session["service_id"],
        start_local=start_local,
    )

    assert appointment.id is not None
    assert appointment.status == "confirmed"

    slots = get_available_slots(
        stylist_id=db_session["stylist_id"],
        service_id=db_session["service_id"],
        day=day,
    )

    assert "09:00" not in slots
    assert "09:30" not in slots
    assert "10:00" in slots


def test_duplicate_booking_is_rejected(db_session):
    day = next_saturday()

    start_local = datetime.combine(
        day,
        time(10, 0),
        tzinfo=SALON_TZ,
    )

    arguments = {
        "customer_id": db_session["customer_id"],
        "stylist_id": db_session["stylist_id"],
        "service_id": db_session["service_id"],
        "start_local": start_local,
    }

    create_booking(**arguments)

    with pytest.raises(
        BookingError,
        match="already booked",
    ):
        create_booking(**arguments)


def test_past_booking_is_rejected(db_session):
    yesterday = (
        datetime.now(SALON_TZ).date()
        - timedelta(days=1)
    )

    start_local = datetime.combine(
        yesterday,
        time(10, 0),
        tzinfo=SALON_TZ,
    )

    with pytest.raises(
        BookingError,
        match="past",
    ):
        create_booking(
            customer_id=db_session["customer_id"],
            stylist_id=db_session["stylist_id"],
            service_id=db_session["service_id"],
            start_local=start_local,
        )
