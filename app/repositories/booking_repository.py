from datetime import date as date_type
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus
from app.repositories.base import BaseRepository

ACTIVE_STATUSES = [BookingStatus.PENDING, BookingStatus.CONFIRMED]


class BookingRepository(BaseRepository[Booking]):
    def __init__(self, db: Session):
        super().__init__(Booking, db)

    def find_conflicting(
        self,
        provider_id: str,
        appointment_date: date_type,
        start_time,
        end_time,
        exclude_booking_id: Optional[str] = None,
    ) -> List[Booking]:
        query = self.db.query(Booking).filter(
            Booking.provider_id == provider_id,
            Booking.appointment_date == appointment_date,
            Booking.status.in_(ACTIVE_STATUSES),
            Booking.start_time < end_time,
            Booking.end_time > start_time,
        )
        if exclude_booking_id:
            query = query.filter(Booking.id != exclude_booking_id)
        return query.all()

    def find_duplicate_customer_booking(
        self, customer_id: str, service_id: str, appointment_date: date_type, start_time
    ) -> Optional[Booking]:
        return (
            self.db.query(Booking)
            .filter(
                Booking.customer_id == customer_id,
                Booking.service_id == service_id,
                Booking.appointment_date == appointment_date,
                Booking.start_time == start_time,
                Booking.status.in_(ACTIVE_STATUSES),
            )
            .first()
        )

    def list_for_customer(
        self, customer_id: str, status: Optional[BookingStatus], skip: int, limit: int
    ) -> Tuple[List[Booking], int]:
        query = self.db.query(Booking).filter(Booking.customer_id == customer_id)
        if status:
            query = query.filter(Booking.status == status)
        total = query.count()
        items = query.order_by(Booking.appointment_date.desc(), Booking.start_time.desc()).offset(skip).limit(
            limit
        ).all()
        return items, total

    def list_for_provider(
        self, provider_id: str, status: Optional[BookingStatus], skip: int, limit: int
    ) -> Tuple[List[Booking], int]:
        query = self.db.query(Booking).filter(Booking.provider_id == provider_id)
        if status:
            query = query.filter(Booking.status == status)
        total = query.count()
        items = query.order_by(Booking.appointment_date.desc(), Booking.start_time.desc()).offset(skip).limit(
            limit
        ).all()
        return items, total

    def list_all(
        self, status: Optional[BookingStatus], skip: int, limit: int
    ) -> Tuple[List[Booking], int]:
        query = self.db.query(Booking)
        if status:
            query = query.filter(Booking.status == status)
        total = query.count()
        items = query.order_by(Booking.appointment_date.desc()).offset(skip).limit(limit).all()
        return items, total

    def upcoming_for_provider(self, provider_id: str, today: date_type) -> List[Booking]:
        return (
            self.db.query(Booking)
            .filter(
                Booking.provider_id == provider_id,
                Booking.appointment_date >= today,
                Booking.status.in_(ACTIVE_STATUSES),
            )
            .order_by(Booking.appointment_date, Booking.start_time)
            .all()
        )

    def todays_for_provider(self, provider_id: str, today: date_type) -> List[Booking]:
        return (
            self.db.query(Booking)
            .filter(
                Booking.provider_id == provider_id,
                Booking.appointment_date == today,
                Booking.status.in_(ACTIVE_STATUSES),
            )
            .order_by(Booking.start_time)
            .all()
        )

    def bookings_needing_reminder(self, target_date: date_type) -> List[Booking]:
        return (
            self.db.query(Booking)
            .filter(Booking.appointment_date == target_date, Booking.status == BookingStatus.CONFIRMED)
            .all()
        )
