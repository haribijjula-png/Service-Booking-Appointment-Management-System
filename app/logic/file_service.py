from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.uploaded_file import UploadedFile, FileCategory
from app.models.user import User, UserRole
from app.repositories.base import BaseRepository
from app.repositories.service_repository import ServiceRepository
from app.repositories.user_repository import UserRepository
from app.utils.file_upload import validate_and_save_upload


class FileService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = BaseRepository(UploadedFile, db)
        self.user_repo = UserRepository(db)
        self.service_repo = ServiceRepository(db)

    async def upload_profile_image(self, user: User, file: UploadFile) -> UploadedFile:
        metadata = await validate_and_save_upload(file, "profiles")
        record = UploadedFile(owner_id=user.id, category=FileCategory.PROFILE_IMAGE, **metadata)
        record = self.repo.create(record)
        self.user_repo.update(user, {"profile_image_url": record.file_path})
        return record

    async def upload_service_image(self, user: User, service_id: str, file: UploadFile) -> UploadedFile:
        service = self.service_repo.get(service_id)
        if not service:
            raise NotFoundException("Service not found")
        if user.role != UserRole.ADMIN and service.provider_id != user.id:
            raise ForbiddenException("You do not have permission to upload images for this service")

        metadata = await validate_and_save_upload(file, "services")
        record = UploadedFile(
            owner_id=user.id, category=FileCategory.SERVICE_IMAGE, related_service_id=service_id, **metadata
        )
        record = self.repo.create(record)
        self.service_repo.update(service, {"image_url": record.file_path})
        return record
