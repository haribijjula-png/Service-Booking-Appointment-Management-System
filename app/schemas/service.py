from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from app.models.service import ServiceStatus
from app.schemas.user import UserPublic


class ServiceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=3000)
    category: str = Field(..., min_length=2, max_length=100)
    duration_minutes: int = Field(..., gt=0, le=1440)
    price: float = Field(..., ge=0)


class ServiceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=3000)
    category: Optional[str] = Field(None, min_length=2, max_length=100)
    duration_minutes: Optional[int] = Field(None, gt=0, le=1440)
    price: Optional[float] = Field(None, ge=0)
    status: Optional[ServiceStatus] = None


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider_id: str
    name: str
    description: Optional[str]
    category: str
    duration_minutes: int
    price: float
    status: ServiceStatus
    image_url: Optional[str]
    created_at: datetime
    updated_at: datetime


class ServiceWithProvider(ServiceResponse):
    provider: UserPublic
