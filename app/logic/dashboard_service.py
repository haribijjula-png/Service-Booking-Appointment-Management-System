from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.booking import Booking, BookingStatus
from app.models.payment import Payment, PaymentStatus
from app.models.service import Service
from app.models.user import User, UserRole
from app.repositories.booking_repository import BookingRepository


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.booking_repo = BookingRepository(db)

    def admin_dashboard(self) -> dict:
        total_customers = self.db.query(User).filter(User.role == UserRole.CUSTOMER).count()
        total_providers = self.db.query(User).filter(User.role == UserRole.PROVIDER).count()
        total_services = self.db.query(Service).count()
        total_bookings = self.db.query(Booking).count()
        completed = self.db.query(Booking).filter(Booking.status == BookingStatus.COMPLETED).count()
        cancelled = self.db.query(Booking).filter(
            Booking.status.in_([BookingStatus.CANCELLED, BookingStatus.REJECTED])
        ).count()
        pending = self.db.query(Booking).filter(Booking.status == BookingStatus.PENDING).count()
        confirmed = self.db.query(Booking).filter(Booking.status == BookingStatus.CONFIRMED).count()

        total_revenue = (
            self.db.query(func.coalesce(func.sum(Payment.amount), 0.0))
            .filter(Payment.status == PaymentStatus.PAID)
            .scalar()
        )

        return {
            "total_customers": total_customers,
            "total_providers": total_providers,
            "total_services": total_services,
            "total_bookings": total_bookings,
            "completed_bookings": completed,
            "cancelled_bookings": cancelled,
            "pending_bookings": pending,
            "confirmed_bookings": confirmed,
            "total_revenue": float(total_revenue or 0.0),
        }

    def provider_dashboard(self, provider: User) -> dict:
        today = date.today()
        todays = self.booking_repo.todays_for_provider(provider.id, today)
        upcoming = self.booking_repo.upcoming_for_provider(provider.id, today)
        completed_count = (
            self.db.query(Booking)
            .filter(Booking.provider_id == provider.id, Booking.status == BookingStatus.COMPLETED)
            .count()
        )

        total_earnings = (
            self.db.query(func.coalesce(func.sum(Payment.amount), 0.0))
            .join(Booking, Booking.id == Payment.booking_id)
            .filter(Booking.provider_id == provider.id, Payment.status == PaymentStatus.PAID)
            .scalar()
        )

        return {
            "todays_appointments": todays,
            "upcoming_appointments_count": len(upcoming),
            "completed_appointments_count": completed_count,
            "total_earnings": float(total_earnings or 0.0),
            "average_rating": provider.average_rating,
            "total_reviews": provider.total_reviews,
        }
