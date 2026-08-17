from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.background.reminders import send_reminders_for_tomorrow
from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post("/trigger-reminders", response_model=MessageResponse)
def trigger_reminders(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Admin-only: manually trigger the appointment reminder job.
    In production this would instead be called by a scheduler (cron / APScheduler)."""
    background_tasks.add_task(send_reminders_for_tomorrow)
    return MessageResponse(message="Reminder job has been queued")
