from datetime import date, timedelta
from app.booking_service import get_available_slots

# Find the next Saturday
today = date.today()
days_until_saturday = (5 - today.weekday()) % 7 or 7
appointment_date = today + timedelta(days=days_until_saturday)

slots = get_available_slots(
    stylist_id=1,  # Emma
    service_id=1,  # Women's Haircut
    day=appointment_date
)

print(f"Appointment date: {appointment_date}")
print(f"Available slots: {slots}")