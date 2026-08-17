from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_provider
from app.db.session import get_db
from app.logic.file_service import FileService
from app.models.user import User
from app.schemas.uploaded_file import UploadedFileResponse

router = APIRouter(prefix="/files", tags=["File Upload"])


@router.post("/profile-image", response_model=UploadedFileResponse, status_code=201)
async def upload_profile_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await FileService(db).upload_profile_image(current_user, file)


@router.post("/services/{service_id}/image", response_model=UploadedFileResponse, status_code=201)
async def upload_service_image(
    service_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db),
):
    return await FileService(db).upload_service_image(current_user, service_id, file)
