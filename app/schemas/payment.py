from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, HttpUrl, ConfigDict, AliasChoices
from uuid import UUID
from app.models.payment import PaymentStatus, Currency


class PaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    currency: Currency
    description: str | None = Field(None, max_length=1024)
    metadata: dict = Field(default_factory=dict)
    web_hook_url: HttpUrl


class PaymentCreateResponse(BaseModel):
    payment_id: UUID
    status: PaymentStatus
    created_at: datetime

class PaymentDetails(BaseModel):
    id: UUID
    status: PaymentStatus
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    currency: Currency
    description: str | None = Field(None, max_length=1024)
    metadata: dict = Field(
        default_factory=dict,
        validation_alias=AliasChoices("payment_metadata", "metadata"),
        serialization_alias="metadata",
    )
    idempotency_key: str
    web_hook_url: str

    created_at: datetime
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)