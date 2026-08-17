import enum
from datetime import datetime

from sqlalchemy import Column, String, Date, Time, Integer, DateTime, Enum, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.db.session import Base
from app.models.user import gen_uuid


class AvailabilityStatus(str, enum.Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class ProviderAvailability(Base):
    """
    Represents a block of time on a given date during which a provider is available.
    Bookable sub-slots are derived from (start_time, end_time, slot_duration_minutes).
    """
    __tablename__ = "provider_availabilities"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    provider_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    slot_duration_minutes = Column(Integer, nullable=False, default=30)
    status = Column(Enum(AvailabilityStatus), default=AvailabilityStatus.AVAILABLE, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    provider = relationship("User", back_populates="availabilities", foreign_keys=[provider_id])

    __table_args__ = (
        Index("ix_availability_provider_date", "provider_id", "date"),
    )

    def __repr__(self):
        return f"<Availability provider={self.provider_id} {self.date} {self.start_time}-{self.end_time}>"
