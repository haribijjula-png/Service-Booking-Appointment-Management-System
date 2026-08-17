from typing import List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.service import Service, ServiceStatus
from app.repositories.base import BaseRepository


class ServiceRepository(BaseRepository[Service]):
    def __init__(self, db: Session):
        super().__init__(Service, db)

    def search(
        self,
        skip: int = 0,
        limit: int = 10,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        status: Optional[ServiceStatus] = None,
        provider_id: Optional[str] = None,
    ) -> Tuple[List[Service], int]:
        query = self.db.query(Service)

        if keyword:
            like = f"%{keyword}%"
            query = query.filter(or_(Service.name.ilike(like), Service.description.ilike(like)))
        if category:
            query = query.filter(Service.category.ilike(category))
        if min_price is not None:
            query = query.filter(Service.price >= min_price)
        if max_price is not None:
            query = query.filter(Service.price <= max_price)
        if status:
            query = query.filter(Service.status == status)
        if provider_id:
            query = query.filter(Service.provider_id == provider_id)

        total = query.count()
        items = query.order_by(Service.created_at.desc()).offset(skip).limit(limit).all()
        return items, total
