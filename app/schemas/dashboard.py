from typing import List

from pydantic import BaseModel

from app.schemas.booking import BookingResponse


class AdminDashboardResponse(BaseModel):
    total_customers: int
    total_providers: int
    total_services: int
    total_bookings: int
    completed_bookings: int
    cancelled_bookings: int
    pending_bookings: int
    confirmed_bookings: int
    total_revenue: float


class ProviderDashboardResponse(BaseModel):
    todays_appointments: List[BookingResponse]
    upcoming_appointments_count: int
    completed_appointments_count: int
    total_earnings: float
    average_rating: float
    total_reviews: int
