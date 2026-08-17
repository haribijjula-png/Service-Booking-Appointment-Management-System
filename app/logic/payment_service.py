import random
import string

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException, ForbiddenException
from app.logic.notification_service import notify
from app.models.booking import Booking, BookingStatus
from app.models.notification import NotificationType
from app.models.payment import Payment, PaymentStatus
from app.models.user import User, UserRole
from app.repositories.booking_repository import BookingRepository
from app.repositories.payment_repository import PaymentRepository
from app.schemas.payment import PaymentCreate


def _generate_transaction_ref() -> str:
    return "TXN-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))


class PaymentService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = PaymentRepository(db)
        self.booking_repo = BookingRepository(db)

    def create_payment(self, current_user: User, payload: PaymentCreate) -> Payment:
        booking = self.booking_repo.get(payload.booking_id)
        if not booking:
            raise NotFoundException("Booking not found")
        if current_user.role != UserRole.ADMIN and booking.customer_id != current_user.id:
            raise ForbiddenException("You can only pay for your own bookings")
        if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
            raise ConflictException("Payment can only be made for pending or confirmed bookings")
        if self.repo.get_by_booking(booking.id):
            raise ConflictException("A payment already exists for this booking")

        # Simulated payment gateway: succeeds unless amount is exactly 0
        status = PaymentStatus.PAID if booking.total_amount > 0 else PaymentStatus.FAILED

        payment = Payment(
            booking_id=booking.id,
            amount=booking.total_amount,
            payment_method=payload.payment_method,
            status=status,
            transaction_ref=_generate_transaction_ref() if status == PaymentStatus.PAID else None,
        )
        payment = self.repo.create(payment)

        notify(
            self.db, booking.customer_id, NotificationType.PAYMENT_UPDATE, "Payment update",
            f"Your payment of {booking.total_amount} for booking {booking.id} is now '{status.value}'.",
            related_booking_id=booking.id,
        )
        return payment

    def get(self, payment_id: str, current_user: User) -> Payment:
        payment = self.repo.get(payment_id)
        if not payment:
            raise NotFoundException("Payment not found")
        booking = self.booking_repo.get(payment.booking_id)
        if current_user.role != UserRole.ADMIN and current_user.id not in (booking.customer_id, booking.provider_id):
            raise ForbiddenException("You do not have access to this payment")
        return payment

    def refund(self, payment_id: str, current_user: User) -> Payment:
        payment = self.get(payment_id, current_user)
        if payment.status != PaymentStatus.PAID:
            raise ConflictException("Only paid payments can be refunded")
        payment = self.repo.update(payment, {"status": PaymentStatus.REFUNDED})

        booking = self.booking_repo.get(payment.booking_id)
        notify(
            self.db, booking.customer_id, NotificationType.PAYMENT_UPDATE, "Payment refunded",
            f"Your payment of {payment.amount} for booking {booking.id} has been refunded.",
            related_booking_id=booking.id,
        )
        return payment
