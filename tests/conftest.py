
import os
from datetime import time

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models import (
    Customer,
    Service,
    Stylist,
    StylistService,
    WorkingHour,
)
import app.api as api_module
import app.tools as tools_module
import app.booking_service as booking_service


# Reuse the working development connection credentials,
# but connect to a separate test database.
TEST_DATABASE_URL = make_url(settings.database_url).set(
    database="salonai_test",
    host="127.0.0.1",
)


@pytest.fixture
def db_session(monkeypatch):
    override = os.environ.get("SALONAI_TEST_DATABASE_URL")

    url = make_url(override) if override else TEST_DATABASE_URL

    if url.database != "salonai_test":
        raise RuntimeError(
            "Refusing to run tests against a non-test database."
        )

    engine = create_engine(url, pool_pre_ping=True)

    # Check the actual database, not just the URL.
    with engine.connect() as check:
        database_name = check.execute(
            text("SELECT current_database()")
        ).scalar_one()

    if database_name != "salonai_test":
        engine.dispose()
        raise RuntimeError("Connected to an unexpected database.")

    connection = engine.connect()
    transaction = connection.begin()

    test_session_factory = sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )

    
    monkeypatch.setattr(
        booking_service,
        "SessionLocal",
        test_session_factory,
    )

    monkeypatch.setattr(
        tools_module,
        "SessionLocal",
        test_session_factory,
    )

    monkeypatch.setattr(
        api_module,
        "SessionLocal",
        test_session_factory,
    )


    try:
        with test_session_factory() as db:
            customer = Customer(
                name="Test Customer",
                email="test@example.test",
            )
            stylist = Stylist(name="Emma")
            service = Service(
                name="Women's Haircut",
                duration_minutes=60,
                price=55,
            )

            db.add_all([customer, stylist, service])
            db.flush()

            db.add(
                StylistService(
                    stylist_id=stylist.id,
                    service_id=service.id,
                )
            )

            for weekday in range(6):
                db.add(
                    WorkingHour(
                        stylist_id=stylist.id,
                        weekday=weekday,
                        start_time=time(9, 0),
                        end_time=time(18, 0),
                    )
                )

            db.commit()

            ids = {
                "customer_id": customer.id,
                "stylist_id": stylist.id,
                "service_id": service.id,
            }

        yield ids

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture
def clean_proposals():
    tools_module.booking_proposals.clear()

    yield

    tools_module.booking_proposals.clear()
