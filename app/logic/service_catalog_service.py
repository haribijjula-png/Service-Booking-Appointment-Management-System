from typing import Optional, Tuple, List

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException, ForbiddenException
from app.models.service import Service, ServiceStatus
from app.models.user import User, UserRole
from app.repositories.service_repository import ServiceRepository
from app.schemas.service import ServiceCreate, ServiceUpdate


class ServiceCatalogService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ServiceRepository(db)

    def create(self, provider: User, payload: ServiceCreate) -> Service:
        service = Service(provider_id=provider.id, **payload.model_dump())
        return self.repo.create(service)

    def get(self, service_id: str) -> Service:
        service = self.repo.get(service_id)
        if not service:
            raise NotFoundException("Service not found")
        return service

    def search(
        self,
        page: int,
        page_size: int,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        status: Optional[ServiceStatus] = None,
        provider_id: Optional[str] = None,
    ) -> Tuple[List[Service], int]:
        skip = (page - 1) * page_size
        return self.repo.search(
            skip=skip,
            limit=page_size,
            keyword=keyword,
            category=category,
            min_price=min_price,
            max_price=max_price,
            status=status,
            provider_id=provider_id,
        )

    def update(self, service_id: str, current_user: User, payload: ServiceUpdate) -> Service:
        service = self.get(service_id)
        self._assert_owner_or_admin(service, current_user)
        data = payload.model_dump(exclude_unset=True)
        return self.repo.update(service, data)

    def delete(self, service_id: str, current_user: User) -> None:
        service = self.get(service_id)
        self._assert_owner_or_admin(service, current_user)
        self.repo.delete(service)

    def set_image(self, service_id: str, current_user: User, image_url: str) -> Service:
        service = self.get(service_id)
        self._assert_owner_or_admin(service, current_user)
        return self.repo.update(service, {"image_url": image_url})

    @staticmethod
    def _assert_owner_or_admin(service: Service, current_user: User) -> None:
        if current_user.role != UserRole.ADMIN and service.provider_id != current_user.id:
            raise ForbiddenException("You do not have permission to modify this service")
