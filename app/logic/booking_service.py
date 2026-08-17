from datetime import datetime, timedelta
from typing import Optional, Tuple, List

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException, ForbiddenException, ValidationException
from app.logic.notification_service import notify
from app.models.booking import Booking, BookingStatus
from app.models.notification import NotificationType
from app.models.service import Service, ServiceStatus
from app.models.availability import AvailabilityStatus
from app.models.user import User, UserRole
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.booking_repository import BookingRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.booking import BookingCreate, BookingReschedule, BookingCancel


class BookingService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = BookingRepository(db)
        self.service_repo = ServiceRepository(db)
        self.availability_repo = AvailabilityRepository(db)

    # ---------- Creation ----------

    def create(self, customer: User, payload: BookingCreate) -> Booking:
        service = self.service_repo.get(payload.service_id)
        if not service:
            raise NotFoundException("Service not found")
        if service.status != ServiceStatus.ACTIVE:
            raise ConflictException("This service is not currently active")

        end_dt = datetime.combine(payload.appointment_date, payload.start_time) + timedelta(
            minutes=service.duration_minutes
        )
        end_time = end_dt.time()
        if end_dt.date() != payload.appointment_date:
            raise ValidationException("Appointment cannot cross midnight; choose an earlier start time")

        # Provider must have an available block covering this slot
        self._assert_provider_available(service.provider_id, payload.appointment_date, payload.start_time, end_time)

        # Slot must not already be booked (conflict check against active bookings)
        conflicts = self.repo.find_conflicting(
            service.provider_id, payload.appointment_date, payload.start_time, end_time
        )
        if conflicts:
            raise ConflictException("This time slot is no longer available")

        # No duplicate bookings by the same customer for the same slot
        duplicate = self.repo.find_duplicate_customer_booking(
            customer.id, service.id, payload.appointment_date, payload.start_time
        )
        if duplicate:
            raise ConflictException("You already have a booking for this service at this time")

        booking = Booking(
            customer_id=customer.id,
            service_id=service.id,
            provider_id=service.provider_id,
            appointment_date=payload.appointment_date,
            start_time=payload.start_time,
            end_time=end_time,
            total_amount=service.price,
            status=BookingStatus.PENDING,
        )
        booking = self.repo.create(booking)

        notify(
            self.db,
            service.provider_id,
            NotificationType.BOOKING_CREATED,
            "New booking request",
            f"{customer.full_name} requested to book '{service.name}' on {payload.appointment_date} at {payload.start_time}.",
            related_booking_id=booking.id,
        )
        return booking

    # ---------- Listing ----------

    def list_for_customer(self, customer_id: str, status: Optional[BookingStatus], page: int, page_size: int):
        skip = (page - 1) * page_size
        return self.repo.list_for_customer(customer_id, status, skip, page_size)

    def list_for_provider(self, provider_id: str, status: Optional[BookingStatus], page: int, page_size: int):
        skip = (page - 1) * page_size
        return self.repo.list_for_provider(provider_id, status, skip, page_size)

    def list_all(self, status: Optional[BookingStatus], page: int, page_size: int):
        skip = (page - 1) * page_size
        return self.repo.list_all(status, skip, page_size)

    def get(self, booking_id: str, current_user: User) -> Booking:
        booking = self.repo.get(booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        self._assert_participant(booking, current_user)
        return booking

    # ---------- Provider actions ----------

    def confirm(self, booking_id: str, provider: User) -> Booking:
        booking = self._get_as_provider(booking_id, provider)
        if booking.status != BookingStatus.PENDING:
            raise ConflictException("Only pending bookings can be confirmed")
        booking = self.repo.update(booking, {"status": BookingStatus.CONFIRMED})
        notify(
            self.db, booking.customer_id, NotificationType.BOOKING_CONFIRMED, "Booking confirmed",
            f"Your booking on {booking.appointment_date} at {booking.start_time} has been confirmed.",
            related_booking_id=booking.id,
        )
        return booking

    def reject(self, booking_id: str, provider: User, reason: Optional[str]) -> Booking:
        booking = self._get_as_provider(booking_id, provider)
        if booking.status != BookingStatus.PENDING:
            raise ConflictException("Only pending bookings can be rejected")
        booking = self.repo.update(
            booking, {"status": BookingStatus.REJECTED, "cancellation_reason": reason}
        )
        notify(
            self.db, booking.customer_id, NotificationType.BOOKING_REJECTED, "Booking rejected",
            f"Your booking request on {booking.appointment_date} at {booking.start_time} was rejected.",
            related_booking_id=booking.id,
        )
        return booking

    def complete(self, booking_id: str, provider: User) -> Booking:
        booking = self._get_as_provider(booking_id, provider)
        if booking.status != BookingStatus.CONFIRMED:
            raise ConflictException("Only confirmed bookings can be marked as completed")
        booking = self.repo.update(booking, {"status": BookingStatus.COMPLETED})
        notify(
            self.db, booking.customer_id, NotificationType.BOOKING_COMPLETED, "Appointment completed",
            f"Your appointment on {booking.appointment_date} has been marked as completed. We'd love your feedback!",
            related_booking_id=booking.id,
        )
        return booking

    # ---------- Customer actions ----------

    def cancel(self, booking_id: str, current_user: User, reason: Optional[str]) -> Booking:
        booking = self.repo.get(booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        self._assert_participant(booking, current_user)
        if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
            raise ConflictException("Only pending or confirmed bookings can be cancelled")

        booking = self.repo.update(
            booking, {"status": BookingStatus.CANCELLED, "cancellation_reason": reason}
        )
        other_party_id = booking.provider_id if current_user.id == booking.customer_id else booking.customer_id
        notify(
            self.db, other_party_id, NotificationType.BOOKING_CANCELLED, "Booking cancelled",
            f"The booking on {booking.appointment_date} at {booking.start_time} was cancelled.",
            related_booking_id=booking.id,
        )
        return booking

    def reschedule(self, booking_id: str, customer: User, payload: BookingReschedule) -> Booking:
        booking = self.repo.get(booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        if booking.customer_id != customer.id:
            raise ForbiddenException("You can only reschedule your own bookings")
        if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
            raise ConflictException("Only pending or confirmed bookings can be rescheduled")

        service = self.service_repo.get(booking.service_id)
        duration = timedelta(minutes=service.duration_minutes)
        end_dt = datetime.combine(payload.appointment_date, payload.start_time) + duration
        end_time = end_dt.time()

        self._assert_provider_available(booking.provider_id, payload.appointment_date, payload.start_time, end_time)
        conflicts = self.repo.find_conflicting(
            booking.provider_id, payload.appointment_date, payload.start_time, end_time,
            exclude_booking_id=booking.id,
        )
        if conflicts:
            raise ConflictException("The requested time slot is not available")

        # Cancel old, create new booking that references it (keeps full history)
        old_id = booking.id
        self.repo.update(booking, {"status": BookingStatus.CANCELLED, "cancellation_reason": "Rescheduled"})

        new_booking = Booking(
            customer_id=booking.customer_id,
            service_id=booking.service_id,
            provider_id=booking.provider_id,
            appointment_date=payload.appointment_date,
            start_time=payload.start_time,
            end_time=end_time,
            total_amount=booking.total_amount,
            status=BookingStatus.PENDING,
            rescheduled_from_id=old_id,
        )
        new_booking = self.repo.create(new_booking)

        notify(
            self.db, booking.provider_id, NotificationType.BOOKING_RESCHEDULED, "Booking rescheduled",
            f"A booking was rescheduled to {payload.appointment_date} at {payload.start_time}.",
            related_booking_id=new_booking.id,
        )
        return new_booking

    # ---------- Helpers ----------

    def _assert_provider_available(self, provider_id: str, appointment_date, start_time, end_time) -> None:
        blocks = self.availability_repo.list_for_provider(provider_id, appointment_date)
        covered = any(
            b.status == AvailabilityStatus.AVAILABLE and b.start_time <= start_time and b.end_time >= end_time
            for b in blocks
        )
        if not covered:
            raise ConflictException("Provider is not available for the requested time slot")

    def _assert_participant(self, booking: Booking, user: User) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.id not in (booking.customer_id, booking.provider_id):
            raise ForbiddenException("You do not have access to this booking")

    def _get_as_provider(self, booking_id: str, provider: User) -> Booking:
        booking = self.repo.get(booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        if provider.role != UserRole.ADMIN and booking.provider_id != provider.id:
            raise ForbiddenException("You do not have permission to act on this booking")
        return booking
