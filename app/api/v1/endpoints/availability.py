from datetime import date as date_type
from typing import Optional

from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from app.core.dependencies import require_provider, require_admin_or_provider
from app.db.session import get_db
from app.logic.availability_service import AvailabilityService
from app.models.user import User
from app.schemas.availability import (
    AvailabilityCreate, AvailabilityUpdate, AvailabilityResponse, AvailableSlotsResponse,
)

router = APIRouter(tags=["Provider Availability"])


@router.post("/availability", response_model=AvailabilityResponse, status_code=201)
def create_availability(
    payload: AvailabilityCreate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return AvailabilityService(db).create(current_user, payload)


@router.get("/availability", response_model=list[AvailabilityResponse])
def list_availability(
    provider_id: str = Query(...),
    on_date: Optional[date_type] = Query(None, alias="date"),
    db: Session = Depends(get_db),
):
    return AvailabilityService(db).list_for_provider(provider_id, on_date)


@router.put("/availability/{availability_id}", response_model=AvailabilityResponse)
def update_availability(
    availability_id: str,
    payload: AvailabilityUpdate,
    current_user: User = Depends(require_admin_or_provider),
    db: Session = Depends(get_db),
):
    return AvailabilityService(db).update(availability_id, current_user, payload)


@router.delete("/availability/{availability_id}", status_code=204)
def delete_availability(
    availability_id: str,
    current_user: User = Depends(require_admin_or_provider),
    db: Session = Depends(get_db),
):
    AvailabilityService(db).delete(availability_id, current_user)


@router.get("/providers/{provider_id}/slots", response_model=AvailableSlotsResponse)
def get_provider_slots(
    provider_id: str,
    on_date: date_type = Query(..., alias="date"),
    db: Session = Depends(get_db),
):
    slots = AvailabilityService(db).get_available_slots(provider_id, on_date)
    return AvailableSlotsResponse(provider_id=provider_id, date=on_date, slots=slots)
