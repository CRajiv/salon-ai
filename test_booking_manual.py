
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.booking_service import (
    BookingError,
    create_booking,
    get_available_slots,
)

salon_tz = ZoneInfo("America/New_York")

today = date.today()
days_until_saturday = (5 - today.weekday()) % 7 or 7
appointment_date = today + timedelta(days=days_until_saturday)

slots = get_available_slots(
    stylist_id=1,
    service_id=1,
    day=appointment_date,
)

print("Available slots before booking:", slots)

if not slots:
    raise SystemExit("No available slots to test.")

start_time = datetime.strptime(
    slots[0],
    "%H:%M",
).time()

start_local = datetime.combine(
    appointment_date,
    start_time,
    tzinfo=salon_tz,
)

booking = create_booking(
    customer_id=1,
    stylist_id=1,
    service_id=1,
    start_local=start_local,
)

print("Booking created:", booking.id)

slots_after = get_available_slots(
    stylist_id=1,
    service_id=1,
    day=appointment_date,
)

print("Available slots after booking:", slots_after)

try:
    create_booking(
        customer_id=1,
        stylist_id=1,
        service_id=1,
        start_local=start_local,
    )

    print("ERROR: Duplicate booking was allowed!")

except BookingError as exc:
    print("Duplicate booking correctly rejected:", exc)
