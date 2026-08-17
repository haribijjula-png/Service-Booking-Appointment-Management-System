import enum
from datetime import datetime

from sqlalchemy import Column, String, Date, Time, Float, DateTime, Enum, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.user import gen_uuid


class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    customer_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = Column(String(36), ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    appointment_date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    total_amount = Column(Float, nullable=False)
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING, nullable=False, index=True)

    cancellation_reason = Column(String(500), nullable=True)
    rescheduled_from_id = Column(String(36), nullable=True)  # points to the original booking id, if rescheduled

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    customer = relationship("User", back_populates="bookings_as_customer", foreign_keys=[customer_id])
    provider = relationship("User", back_populates="bookings_as_provider", foreign_keys=[provider_id])
    service = relationship("Service", back_populates="bookings")
    payment = relationship("Payment", back_populates="booking", uselist=False, cascade="all, delete-orphan")
    review = relationship("Review", back_populates="booking", uselist=False, cascade="all, delete-orphan")

    # NOTE: Double-booking prevention is enforced at the service/repository layer
    # (not via a DB unique constraint) because cancelled/rejected bookings must
    # free up the slot for re-booking while still preserving history.
    __table_args__ = (
        Index("ix_booking_customer_date", "customer_id", "appointment_date"),
        Index("ix_booking_provider_date", "provider_id", "appointment_date"),
    )

    def __repr__(self):
        return f"<Booking {self.id} {self.appointment_date} {self.status}>"
