from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin_or_provider, PaginationParams
from app.db.session import get_db
from app.logic.service_catalog_service import ServiceCatalogService
from app.models.service import ServiceStatus
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.service import ServiceCreate, ServiceUpdate, ServiceResponse

router = APIRouter(prefix="/services", tags=["Services"])


@router.post("", response_model=ServiceResponse, status_code=201)
def create_service(
    payload: ServiceCreate,
    current_user: User = Depends(require_admin_or_provider),
    db: Session = Depends(get_db),
):
    return ServiceCatalogService(db).create(current_user, payload)


@router.get("", response_model=PaginatedResponse[ServiceResponse])
def list_services(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    keyword: Optional[str] = Query(None, description="Search in name/description"),
    category: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    status: Optional[ServiceStatus] = Query(None),
    provider_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    items, total = ServiceCatalogService(db).search(
        page, page_size, keyword, category, min_price, max_price, status, provider_id
    )
    return PaginatedResponse.create(items, total, page, page_size)


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: str, db: Session = Depends(get_db)):
    return ServiceCatalogService(db).get(service_id)


@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: str,
    payload: ServiceUpdate,
    current_user: User = Depends(require_admin_or_provider),
    db: Session = Depends(get_db),
):
    return ServiceCatalogService(db).update(service_id, current_user, payload)


@router.delete("/{service_id}", status_code=204)
def delete_service(
    service_id: str,
    current_user: User = Depends(require_admin_or_provider),
    db: Session = Depends(get_db),
):
    ServiceCatalogService(db).delete(service_id, current_user)
