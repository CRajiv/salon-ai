
from datetime import time
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Customer,
    Stylist,
    Service,
    StylistService,
    WorkingHour,
)


def seed():
    with SessionLocal.begin() as db:

        # Avoid inserting duplicate seed data
        existing = db.scalar(
            select(Stylist.id).limit(1)
        )

        if existing is not None:
            print("Seed data already exists")
            return

        # 1. Create salon services
        services = [
            Service(
                name="Women's Haircut",
                duration_minutes=60,
                price=Decimal("55.00"),
            ),
            Service(
                name="Men's Haircut",
                duration_minutes=30,
                price=Decimal("35.00"),
            ),
            Service(
                name="Hair Coloring",
                duration_minutes=120,
                price=Decimal("120.00"),
            ),
            Service(
                name="Blowout",
                duration_minutes=45,
                price=Decimal("40.00"),
            ),
        ]

        # 2. Create stylists
        stylists = [
            Stylist(name="Emma"),
            Stylist(name="Sophia"),
            Stylist(name="James"),
        ]

        db.add_all(services + stylists)
        db.flush()

        # 3. Create demo customer
        customer = Customer(
            name="Demo Customer",
            email="demo@example.test",
        )

        db.add(customer)

        # 4. Assign services and working hours
        for stylist in stylists:

            for service in services:
                db.add(
                    StylistService(
                        stylist_id=stylist.id,
                        service_id=service.id,
                    )
                )

            # Monday to Saturday, 9 AM - 6 PM
            for weekday in range(6):
                db.add(
                    WorkingHour(
                        stylist_id=stylist.id,
                        weekday=weekday,
                        start_time=time(9, 0),
                        end_time=time(18, 0),
                    )
                )

    print("Salon seed data created successfully!")


if __name__ == "__main__":
    seed()
