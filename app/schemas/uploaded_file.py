from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.uploaded_file import FileCategory


class UploadedFileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_id: str
    category: FileCategory
    original_filename: str
    file_path: str
    content_type: str
    size_bytes: int
    related_service_id: Optional[str]
    created_at: datetime
