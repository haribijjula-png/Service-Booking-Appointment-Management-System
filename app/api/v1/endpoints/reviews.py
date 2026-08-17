from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_customer, get_current_user
from app.db.session import get_db
from app.logic.review_service import ReviewService
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse

router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])


@router.post("", response_model=ReviewResponse, status_code=201)
def create_review(
    payload: ReviewCreate,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    return ReviewService(db).create(current_user, payload)


@router.get("/provider/{provider_id}", response_model=PaginatedResponse[ReviewResponse])
def list_provider_reviews(
    provider_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = ReviewService(db).list_for_provider(provider_id, page, page_size)
    return PaginatedResponse.create(items, total, page, page_size)


@router.put("/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: str,
    payload: ReviewUpdate,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db),
):
    return ReviewService(db).update(review_id, current_user, payload)


@router.delete("/{review_id}", status_code=204)
def delete_review(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ReviewService(db).delete(review_id, current_user)
