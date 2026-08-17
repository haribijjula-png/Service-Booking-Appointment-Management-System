from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, services, availability, bookings, payments, reviews,
    notifications, dashboard, files, reminders,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(services.router)
api_router.include_router(availability.router)
api_router.include_router(bookings.router)
api_router.include_router(payments.router)
api_router.include_router(reviews.router)
api_router.include_router(notifications.router)
api_router.include_router(reminders.router)
api_router.include_router(dashboard.router)
api_router.include_router(files.router)
