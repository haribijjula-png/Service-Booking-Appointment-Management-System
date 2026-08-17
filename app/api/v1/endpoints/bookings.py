from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_customer, require_provider
from app.db.session import get_db
from app.logic.booking_service import BookingService
from app.models.booking import BookingStatus
from app.models.user import User, UserRole
from app.schemas.booking import (
    BookingCreate, BookingResponse, BookingReschedule, BookingCancel, BookingRejectRequest,
)
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("", response_model=BookingResponse, status_code=201)
def create_booking(
    payload: BookingCreate,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    return BookingService(db).create(current_user, payload)


@router.get("", response_model=PaginatedResponse[BookingResponse])
def list_bookings(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[BookingStatus] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns bookings scoped to the caller's role:
    customers see their own bookings, providers see bookings made with them,
    admins see all bookings."""
    service = BookingService(db)
    if current_user.role == UserRole.CUSTOMER:
        items, total = service.list_for_customer(current_user.id, status, page, page_size)
    elif current_user.role == UserRole.PROVIDER:
        items, total = service.list_for_provider(current_user.id, status, page, page_size)
    else:
        items, total = service.list_all(status, page, page_size)
    return PaginatedResponse.create(items, total, page, page_size)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BookingService(db).get(booking_id, current_user)


@router.put("/{booking_id}/confirm", response_model=BookingResponse)
def confirm_booking(
    booking_id: str,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return BookingService(db).confirm(booking_id, current_user)


@router.put("/{booking_id}/reject", response_model=BookingResponse)
def reject_booking(
    booking_id: str,
    payload: BookingRejectRequest,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return BookingService(db).reject(booking_id, current_user, payload.reason)


@router.put("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: str,
    payload: BookingCancel,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return BookingService(db).cancel(booking_id, current_user, payload.reason)


@router.put("/{booking_id}/reschedule", response_model=BookingResponse)
def reschedule_booking(
    booking_id: str,
    payload: BookingReschedule,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    return BookingService(db).reschedule(booking_id, current_user, payload)


@router.put("/{booking_id}/complete", response_model=BookingResponse)
def complete_booking(
    booking_id: str,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return BookingService(db).complete(booking_id, current_user)
