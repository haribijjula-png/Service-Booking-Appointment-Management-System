from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin, require_provider
from app.db.session import get_db
from app.logic.dashboard_service import DashboardService
from app.models.user import User
from app.schemas.dashboard import AdminDashboardResponse, ProviderDashboardResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Reports"])


@router.get("/admin", response_model=AdminDashboardResponse)
def admin_dashboard(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return DashboardService(db).admin_dashboard()


@router.get("/provider", response_model=ProviderDashboardResponse)
def provider_dashboard(
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return DashboardService(db).provider_dashboard(current_user)
