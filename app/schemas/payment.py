from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.payment import PaymentMethod, PaymentStatus


class PaymentCreate(BaseModel):
    booking_id: str
    payment_method: PaymentMethod


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    booking_id: str
    amount: float
    payment_method: PaymentMethod
    payment_date: datetime
    status: PaymentStatus
    transaction_ref: Optional[str]
    created_at: datetime


class RefundResponse(BaseModel):
    payment_id: str
    status: PaymentStatus
    message: str
