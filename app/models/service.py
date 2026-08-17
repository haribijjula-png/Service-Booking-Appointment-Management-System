import enum
from datetime import datetime

from sqlalchemy import Column, String, Float, Integer, DateTime, Enum, ForeignKey, Index, Text
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.user import gen_uuid


class ServiceStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class Service(Base):
    __tablename__ = "services"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    provider_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(150), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=False, index=True)
    duration_minutes = Column(Integer, nullable=False)  # duration of the service
    price = Column(Float, nullable=False, index=True)
    status = Column(Enum(ServiceStatus), default=ServiceStatus.ACTIVE, nullable=False, index=True)
    image_url = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    provider = relationship("User", back_populates="services", foreign_keys=[provider_id])
    bookings = relationship("Booking", back_populates="service")

    __table_args__ = (
        Index("ix_service_category_status", "category", "status"),
    )

    def __repr__(self):
        return f"<Service {self.name}>"
