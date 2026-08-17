from typing import Optional

from sqlalchemy.orm import Session

from app.models.payment import Payment
from app.repositories.base import BaseRepository


class PaymentRepository(BaseRepository[Payment]):
    def __init__(self, db: Session):
        super().__init__(Payment, db)

    def get_by_booking(self, booking_id: str) -> Optional[Payment]:
        return self.db.query(Payment).filter(Payment.booking_id == booking_id).first()
