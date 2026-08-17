import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import ValidationException


async def validate_and_save_upload(file: UploadFile, subdirectory: str) -> dict:
    """Validates file type/size, saves it under UPLOAD_DIR/subdirectory,
    and returns metadata needed to persist an UploadedFile record."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in settings.allowed_image_extensions_list:
        raise ValidationException(
            f"Unsupported file type '{ext}'. Allowed types: {', '.join(settings.allowed_image_extensions_list)}"
        )

    contents = await file.read()
    if len(contents) > settings.max_upload_size_bytes:
        raise ValidationException(
            f"File too large. Maximum allowed size is {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    if len(contents) == 0:
        raise ValidationException("Uploaded file is empty")

    target_dir = Path(settings.UPLOAD_DIR) / subdirectory
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4()}{ext}"
    file_path = target_dir / stored_filename

    with open(file_path, "wb") as f:
        f.write(contents)

    return {
        "original_filename": file.filename,
        "stored_filename": stored_filename,
        "file_path": str(file_path),
        "content_type": file.content_type or "application/octet-stream",
        "size_bytes": len(contents),
    }
