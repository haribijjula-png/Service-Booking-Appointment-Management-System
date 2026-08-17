from typing import Optional, Tuple, List

from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationType
from app.repositories.notification_repository import NotificationRepository
from app.core.exceptions import NotFoundException


def notify(
    db: Session,
    user_id: str,
    type_: NotificationType,
    title: str,
    message: str,
    related_booking_id: Optional[str] = None,
) -> Notification:
    """Create a notification record. Kept as a plain function so any other
    logic module can fire notifications without a circular import."""
    notification = Notification(
        user_id=user_id,
        type=type_,
        title=title,
        message=message,
        related_booking_id=related_booking_id,
    )
    repo = NotificationRepository(db)
    return repo.create(notification)


class NotificationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = NotificationRepository(db)

    def list_for_user(self, user_id: str, page: int, page_size: int) -> Tuple[List[Notification], int]:
        skip = (page - 1) * page_size
        return self.repo.list_for_user(user_id, skip, page_size)

    def mark_read(self, notification_id: str, user_id: str) -> Notification:
        notification = self.repo.get(notification_id)
        if not notification or notification.user_id != user_id:
            raise NotFoundException("Notification not found")
        return self.repo.update(notification, {"is_read": True})
