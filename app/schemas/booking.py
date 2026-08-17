from datetime import date, time, datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from app.models.booking import BookingStatus


class BookingCreate(BaseModel):
    service_id: str
    appointment_date: date
    start_time: time


class BookingReschedule(BaseModel):
    appointment_date: date
    start_time: time


class BookingCancel(BaseModel):
    reason: Optional[str] = Field(None, max_length=500)


class BookingRejectRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=500)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    service_id: str
    provider_id: str
    appointment_date: date
    start_time: time
    end_time: time
    total_amount: float
    status: BookingStatus
    cancellation_reason: Optional[str]
    rescheduled_from_id: Optional[str]
    created_at: datetime
    updated_at: datetime


class BookingDetailResponse(BookingResponse):
    service_name: str
    customer_name: str
    provider_name: str
