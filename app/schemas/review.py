from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class ReviewCreate(BaseModel):
    booking_id: str
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=2000)


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=2000)


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    booking_id: str
    customer_id: str
    provider_id: str
    rating: int
    comment: Optional[str]
    created_at: datetime
    updated_at: datetime


class ProviderRatingSummary(BaseModel):
    provider_id: str
    average_rating: float
    total_reviews: int
