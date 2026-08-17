from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.review import Review
from app.repositories.base import BaseRepository


class ReviewRepository(BaseRepository[Review]):
    def __init__(self, db: Session):
        super().__init__(Review, db)

    def get_by_booking(self, booking_id: str) -> Optional[Review]:
        return self.db.query(Review).filter(Review.booking_id == booking_id).first()

    def list_for_provider(self, provider_id: str, skip: int, limit: int) -> Tuple[List[Review], int]:
        query = self.db.query(Review).filter(Review.provider_id == provider_id)
        total = query.count()
        items = query.order_by(Review.created_at.desc()).offset(skip).limit(limit).all()
        return items, total
