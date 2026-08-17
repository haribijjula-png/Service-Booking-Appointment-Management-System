from datetime import date, time, datetime
from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict, model_validator

from app.models.availability import AvailabilityStatus


class AvailabilityCreate(BaseModel):
    date: date
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(30, gt=0, le=480)

    @model_validator(mode="after")
    def validate_times(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AvailabilityUpdate(BaseModel):
    date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    slot_duration_minutes: Optional[int] = Field(None, gt=0, le=480)
    status: Optional[AvailabilityStatus] = None


class AvailabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider_id: str
    date: date
    start_time: time
    end_time: time
    slot_duration_minutes: int
    status: AvailabilityStatus
    created_at: datetime


class TimeSlot(BaseModel):
    start_time: time
    end_time: time
    is_booked: bool


class AvailableSlotsResponse(BaseModel):
    provider_id: str
    date: date
    slots: List[TimeSlot]
