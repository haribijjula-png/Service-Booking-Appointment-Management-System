from datetime import date as date_type
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.availability import ProviderAvailability
from app.repositories.base import BaseRepository


class AvailabilityRepository(BaseRepository[ProviderAvailability]):
    def __init__(self, db: Session):
        super().__init__(ProviderAvailability, db)

    def list_for_provider(
        self, provider_id: str, on_date: Optional[date_type] = None
    ) -> List[ProviderAvailability]:
        query = self.db.query(ProviderAvailability).filter(
            ProviderAvailability.provider_id == provider_id
        )
        if on_date:
            query = query.filter(ProviderAvailability.date == on_date)
        return query.order_by(ProviderAvailability.date, ProviderAvailability.start_time).all()

    def find_overlapping(
        self, provider_id: str, on_date: date_type, start_time, end_time, exclude_id: Optional[str] = None
    ) -> List[ProviderAvailability]:
        query = self.db.query(ProviderAvailability).filter(
            ProviderAvailability.provider_id == provider_id,
            ProviderAvailability.date == on_date,
            ProviderAvailability.start_time < end_time,
            ProviderAvailability.end_time > start_time,
        )
        if exclude_id:
            query = query.filter(ProviderAvailability.id != exclude_id)
        return query.all()
