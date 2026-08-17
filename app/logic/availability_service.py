from datetime import date as date_type, datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException, ForbiddenException
from app.models.availability import ProviderAvailability, AvailabilityStatus
from app.models.booking import Booking, BookingStatus
from app.models.user import User, UserRole
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.booking_repository import BookingRepository, ACTIVE_STATUSES
from app.schemas.availability import AvailabilityCreate, AvailabilityUpdate, TimeSlot


class AvailabilityService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AvailabilityRepository(db)
        self.booking_repo = BookingRepository(db)

    def create(self, provider: User, payload: AvailabilityCreate) -> ProviderAvailability:
        overlapping = self.repo.find_overlapping(
            provider.id, payload.date, payload.start_time, payload.end_time
        )
        if overlapping:
            raise ConflictException(
                "This time range overlaps with an existing availability slot for the given date"
            )
        availability = ProviderAvailability(provider_id=provider.id, **payload.model_dump())
        return self.repo.create(availability)

    def list_for_provider(self, provider_id: str, on_date: Optional[date_type]) -> List[ProviderAvailability]:
        return self.repo.list_for_provider(provider_id, on_date)

    def update(self, availability_id: str, current_user: User, payload: AvailabilityUpdate) -> ProviderAvailability:
        availability = self._get_owned(availability_id, current_user)
        data = payload.model_dump(exclude_unset=True)

        new_date = data.get("date", availability.date)
        new_start = data.get("start_time", availability.start_time)
        new_end = data.get("end_time", availability.end_time)
        if new_end <= new_start:
            raise ConflictException("end_time must be after start_time")

        overlapping = self.repo.find_overlapping(
            availability.provider_id, new_date, new_start, new_end, exclude_id=availability.id
        )
        if overlapping:
            raise ConflictException("This time range overlaps with an existing availability slot")

        return self.repo.update(availability, data)

    def delete(self, availability_id: str, current_user: User) -> None:
        availability = self._get_owned(availability_id, current_user)
        self.repo.delete(availability)

    def get_available_slots(self, provider_id: str, on_date: date_type) -> List[TimeSlot]:
        """Generate bookable sub-slots from the provider's availability blocks for a date,
        and mark which ones are already booked."""
        blocks = self.repo.list_for_provider(provider_id, on_date)
        active_bookings = [
            b
            for b in self.booking_repo.list_for_provider(provider_id, None, 0, 1000)[0]
            if b.appointment_date == on_date and b.status in ACTIVE_STATUSES
        ]
        booked_starts = {b.start_time for b in active_bookings}

        slots: List[TimeSlot] = []
        for block in blocks:
            if block.status != AvailabilityStatus.AVAILABLE:
                continue
            cursor = datetime.combine(on_date, block.start_time)
            end = datetime.combine(on_date, block.end_time)
            step = timedelta(minutes=block.slot_duration_minutes)
            while cursor + step <= end:
                slot_start = cursor.time()
                slot_end = (cursor + step).time()
                slots.append(
                    TimeSlot(
                        start_time=slot_start,
                        end_time=slot_end,
                        is_booked=slot_start in booked_starts,
                    )
                )
                cursor += step
        return slots

    def _get_owned(self, availability_id: str, current_user: User) -> ProviderAvailability:
        availability = self.repo.get(availability_id)
        if not availability:
            raise NotFoundException("Availability not found")
        if current_user.role != UserRole.ADMIN and availability.provider_id != current_user.id:
            raise ForbiddenException("You do not have permission to modify this availability")
        return availability
