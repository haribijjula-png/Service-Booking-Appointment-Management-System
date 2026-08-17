"""
Background task(s) for appointment reminders.

`send_reminders_for_tomorrow` is designed to be triggered:
  - via FastAPI's BackgroundTasks after relevant requests (demo-friendly), or
  - via an external scheduler (cron / APScheduler / Celery beat) hitting a
    trigger endpoint or calling this function directly in a real deployment.
"""
from datetime import date, timedelta

from app.db.session import SessionLocal
from app.logic.notification_service import notify
from app.models.notification import NotificationType
from app.repositories.booking_repository import BookingRepository


def send_reminders_for_tomorrow() -> int:
    """Finds all confirmed bookings for tomorrow and sends a reminder notification.
    Returns the number of reminders sent. Uses its own DB session since it
    runs outside the request/response cycle."""
    db = SessionLocal()
    try:
        repo = BookingRepository(db)
        target_date = date.today() + timedelta(days=1)
        bookings = repo.bookings_needing_reminder(target_date)

        count = 0
        for booking in bookings:
            notify(
                db,
                booking.customer_id,
                NotificationType.APPOINTMENT_REMINDER,
                "Upcoming appointment reminder",
                f"Reminder: you have an appointment on {booking.appointment_date} at {booking.start_time}.",
                related_booking_id=booking.id,
            )
            notify(
                db,
                booking.provider_id,
                NotificationType.APPOINTMENT_REMINDER,
                "Upcoming appointment reminder",
                f"Reminder: you have an appointment on {booking.appointment_date} at {booking.start_time}.",
                related_booking_id=booking.id,
            )
            count += 1
        return count
    finally:
        db.close()
