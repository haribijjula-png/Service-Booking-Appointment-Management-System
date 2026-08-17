import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Boolean, DateTime, Enum, Float, Integer
from sqlalchemy.orm import relationship

from app.db.session import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    PROVIDER = "provider"
    CUSTOMER = "customer"


def gen_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.CUSTOMER, index=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Profile / provider-specific fields
    profile_image_url = Column(String(255), nullable=True)
    bio = Column(String(1000), nullable=True)

    # Denormalized rating cache for providers (kept in sync via review service)
    average_rating = Column(Float, default=0.0, nullable=False)
    total_reviews = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    services = relationship("Service", back_populates="provider", cascade="all, delete-orphan",
                             foreign_keys="Service.provider_id")
    availabilities = relationship("ProviderAvailability", back_populates="provider",
                                   cascade="all, delete-orphan", foreign_keys="ProviderAvailability.provider_id")
    bookings_as_customer = relationship("Booking", back_populates="customer",
                                         foreign_keys="Booking.customer_id")
    bookings_as_provider = relationship("Booking", back_populates="provider",
                                         foreign_keys="Booking.provider_id")
    reviews_written = relationship("Review", back_populates="customer",
                                    foreign_keys="Review.customer_id")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    uploaded_files = relationship("UploadedFile", back_populates="owner", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
