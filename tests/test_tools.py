
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from app import tools
from app.models import Appointment


SALON_TZ = ZoneInfo("America/New_York")


def next_saturday():
    today = datetime.now(SALON_TZ).date()
    days_ahead = (5 - today.weekday()) % 7 or 7
    return today + timedelta(days=days_ahead)


def test_get_services(db_session):
    result = tools.get_services.invoke({})

    assert len(result) == 1
    assert result[0]["name"] == "Women's Haircut"
    assert result[0]["minutes"] == 60
    assert float(result[0]["price"]) == 55


def test_get_stylists(db_session):
    result = tools.get_stylists.invoke({})

    assert len(result) == 1
    assert result[0]["name"] == "Emma"
    assert result[0]["id"] == db_session["stylist_id"]


def test_get_available_slots_tool(db_session):
    day = next_saturday()

    result = tools.get_available_slots.invoke({
        "stylist": "emma",
        "service": "women's haircut",
        "date": day.isoformat(),
    })

    assert result["stylist"] == "Emma"
    assert result["service"] == "Women's Haircut"
    assert "09:00" in result["available_times"]
    assert "17:00" in result["available_times"]


def test_proposal_does_not_create_booking(
    db_session,
    clean_proposals,
):
    day = next_saturday()

    result = tools.propose_booking.invoke({
        "stylist": "Emma",
        "service": "Women's Haircut",
        "date": day.isoformat(),
        "time": "10:00",
    })

    assert result["status"] == "awaiting_confirmation"
    assert result["reservation_held"] is False

    token = result["confirmation_token"]

    assert token in tools.booking_proposals
    assert result["confirmation_instruction"] == f"/confirm {token}"

    # Verify proposal creation did not insert an appointment.
    with tools.SessionLocal() as db:
        appointments = db.scalars(
            select(Appointment)
        ).all()

    assert appointments == []


def test_invalid_confirmation_token(
    db_session,
    clean_proposals,
):
    result = tools.confirm_booking("INVALIDTOKEN")

    assert result == {
        "error": "Invalid or expired confirmation token."
    }


def test_confirmation_creates_booking(
    db_session,
    clean_proposals,
    monkeypatch,
):
    day = next_saturday()

    proposal = tools.propose_booking.invoke({
        "stylist": "Emma",
        "service": "Women's Haircut",
        "date": day.isoformat(),
        "time": "10:00",
    })

    token = proposal["confirmation_token"]

    # Patch only the demo customer ID while preserving
    # the real booking service and PostgreSQL transaction.
    original_create_booking = tools.create_booking

    def create_booking_for_test_customer(
        customer_id,
        stylist_id,
        service_id,
        start_local,
    ):
        return original_create_booking(
            customer_id=db_session["customer_id"],
            stylist_id=stylist_id,
            service_id=service_id,
            start_local=start_local,
        )

    monkeypatch.setattr(
        tools,
        "create_booking",
        create_booking_for_test_customer,
    )

    result = tools.confirm_booking(token)

    assert result["status"] == "confirmed"
    assert result["appointment_id"] is not None

    # Verify the appointment really exists in PostgreSQL.
    with tools.SessionLocal() as db:
        appointment = db.get(
            Appointment,
            result["appointment_id"],
        )

        assert appointment is not None
        assert appointment.status == "confirmed"
        assert appointment.customer_id == db_session["customer_id"]

    # The token must be consumed after confirmation.
    assert token not in tools.booking_proposals

    # A second confirmation attempt must fail.
    second_result = tools.confirm_booking(token)

    assert second_result == {
        "error": "Invalid or expired confirmation token."
    }


def test_unavailable_time_rejected(
    db_session,
    clean_proposals,
):
    day = next_saturday()

    result = tools.propose_booking.invoke({
        "stylist": "Emma",
        "service": "Women's Haircut",
        "date": day.isoformat(),
        "time": "18:00",
    })

    assert result["error"] == "Requested time is not available."
    assert tools.booking_proposals == {}


def test_unknown_stylist_rejected(db_session):
    day = next_saturday()

    result = tools.get_available_slots.invoke({
        "stylist": "Unknown Stylist",
        "service": "Women's Haircut",
        "date": day.isoformat(),
    })

    assert result == {"error": "Stylist not found."}


def test_unknown_service_rejected(db_session):
    day = next_saturday()

    result = tools.get_available_slots.invoke({
        "stylist": "Emma",
        "service": "Unknown Service",
        "date": day.isoformat(),
    })

    assert result == {"error": "Service not found."}


def test_invalid_date_rejected(db_session, clean_proposals):
    result = tools.propose_booking.invoke({
        "stylist": "Emma",
        "service": "Women's Haircut",
        "date": "not-a-date",
        "time": "10:00",
    })

    assert "error" in result
    assert tools.booking_proposals == {}


def test_confirmation_fails_if_slot_taken(
    db_session,
    clean_proposals,
    monkeypatch,
):
    day = next_saturday()

    proposal = tools.propose_booking.invoke({
        "stylist": "Emma",
        "service": "Women's Haircut",
        "date": day.isoformat(),
        "time": "10:00",
    })

    assert proposal["status"] == "awaiting_confirmation"

    token = proposal["confirmation_token"]
    proposed = tools.booking_proposals[token]

    # Another customer books the slot before confirmation.
    from app.booking_service import create_booking

    create_booking(
        customer_id=db_session["customer_id"],
        stylist_id=proposed["stylist_id"],
        service_id=proposed["service_id"],
        start_local=proposed["start_local"],
    )

    # The booking service must reject the stale proposal.
    original_create_booking = tools.create_booking

    def create_booking_for_test_customer(
        customer_id,
        stylist_id,
        service_id,
        start_local,
    ):
        return original_create_booking(
            customer_id=db_session["customer_id"],
            stylist_id=stylist_id,
            service_id=service_id,
            start_local=start_local,
        )

    monkeypatch.setattr(
        tools,
        "create_booking",
        create_booking_for_test_customer,
    )

    result = tools.confirm_booking(token)

    assert result["status"] == "failed"
    assert "already booked" in result["error"]

    # Even a failed confirmation consumes its token.
    assert token not in tools.booking_proposals

    retry = tools.confirm_booking(token)

    assert retry == {
        "error": "Invalid or expired confirmation token."
    }


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app import tools as salon_tools


def test_confirmation_token_consumed_only_once(monkeypatch):
    token = "CONCUR01"

    salon_tools.booking_proposals[token] = {
        "stylist_id": 1,
        "service_id": 1,
        "start_local": "2030-01-15T10:00:00",
        "session_id": "session-a",
    }

    barrier = Barrier(2)

    class FakeAppointment:
        id = 123

    def fake_create_booking(**kwargs):
        return FakeAppointment()

    monkeypatch.setattr(
        salon_tools,
        "create_booking",
        fake_create_booking,
    )

    def attempt_confirmation():
        barrier.wait()
        return salon_tools.confirm_booking(
            token,
            session_id="session-a",
        )

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(attempt_confirmation)
                for _ in range(2)
            ]
            results = [future.result() for future in futures]

        assert sum(
            result.get("status") == "confirmed"
            for result in results
        ) == 1

        assert sum(
            result.get("error")
            == "Invalid or expired confirmation token."
            for result in results
        ) == 1

        assert token not in salon_tools.booking_proposals

    finally:
        salon_tools.booking_proposals.pop(token, None)
