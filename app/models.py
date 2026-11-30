
from datetime import datetime, time
from decimal import Decimal

from sqlalchemy import (
    String, Integer, ForeignKey, Numeric,
    Time, DateTime, UniqueConstraint,
    CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ENUM

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(
        String(200), unique=True
    )


class Stylist(Base):
    __tablename__ = "stylists"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(
        String(100), unique=True
    )
    duration_minutes: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    __table_args__ = (
        CheckConstraint("duration_minutes > 0"),
        CheckConstraint("price >= 0"),
    )


class StylistService(Base):
    __tablename__ = "stylist_services"

    stylist_id: Mapped[int] = mapped_column(
        ForeignKey("stylists.id"), primary_key=True
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id"), primary_key=True
    )


class WorkingHour(Base):
    __tablename__ = "working_hours"

    id: Mapped[int] = mapped_column(primary_key=True)
    stylist_id: Mapped[int] = mapped_column(
        ForeignKey("stylists.id")
    )
    # Monday=0, Sunday=6
    weekday: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)

    __table_args__ = (
        UniqueConstraint("stylist_id", "weekday"),
        CheckConstraint("weekday BETWEEN 0 AND 6"),
        CheckConstraint("start_time < end_time"),
    )


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id")
    )
    stylist_id: Mapped[int] = mapped_column(
        ForeignKey("stylists.id")
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id")
    )

    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )
    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    status: Mapped[str] = mapped_column(
        String(20), default="confirmed",
        server_default="confirmed"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("start_at < end_at"),
        CheckConstraint(
            "status IN ('confirmed', 'cancelled')"
        ),
    )
