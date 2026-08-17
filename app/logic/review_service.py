from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException, ForbiddenException
from app.models.booking import Booking, BookingStatus
from app.models.review import Review
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.user_repository import UserRepository
from app.schemas.review import ReviewCreate, ReviewUpdate


class ReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ReviewRepository(db)
        self.booking_repo = BookingRepository(db)
        self.user_repo = UserRepository(db)

    def create(self, customer: User, payload: ReviewCreate) -> Review:
        booking = self.booking_repo.get(payload.booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        if booking.customer_id != customer.id:
            raise ForbiddenException("You can only review your own bookings")
        if booking.status != BookingStatus.COMPLETED:
            raise ConflictException("Only completed bookings can be reviewed")
        if self.repo.get_by_booking(booking.id):
            raise ConflictException("This booking has already been reviewed")

        review = Review(
            booking_id=booking.id,
            customer_id=customer.id,
            provider_id=booking.provider_id,
            rating=payload.rating,
            comment=payload.comment,
        )
        review = self.repo.create(review)
        self._refresh_provider_rating(booking.provider_id)
        return review

    def update(self, review_id: str, customer: User, payload: ReviewUpdate) -> Review:
        review = self.repo.get(review_id)
        if not review:
            raise NotFoundException("Review not found")
        if review.customer_id != customer.id:
            raise ForbiddenException("You can only edit your own review")

        data = payload.model_dump(exclude_unset=True)
        review = self.repo.update(review, data)
        self._refresh_provider_rating(review.provider_id)
        return review

    def delete(self, review_id: str, current_user: User) -> None:
        review = self.repo.get(review_id)
        if not review:
            raise NotFoundException("Review not found")
        if current_user.role.value != "admin" and review.customer_id != current_user.id:
            raise ForbiddenException("You can only delete your own review")
        provider_id = review.provider_id
        self.repo.delete(review)
        self._refresh_provider_rating(provider_id)

    def list_for_provider(self, provider_id: str, page: int, page_size: int):
        skip = (page - 1) * page_size
        return self.repo.list_for_provider(provider_id, skip, page_size)

    def _refresh_provider_rating(self, provider_id: str) -> None:
        result = (
            self.db.query(func.avg(Review.rating), func.count(Review.id))
            .filter(Review.provider_id == provider_id)
            .first()
        )
        avg_rating, total = result[0] or 0.0, result[1] or 0
        provider = self.user_repo.get(provider_id)
        if provider:
            self.user_repo.update(provider, {"average_rating": round(float(avg_rating), 2), "total_reviews": total})
