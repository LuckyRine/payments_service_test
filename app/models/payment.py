import enum
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import text, Numeric, Enum, String, DateTime, func, CheckConstraint, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.db import Base


class Currency(enum.StrEnum):
    USD = 'USD'
    RUB = 'RUB'
    EUR = 'EUR'


class PaymentStatus(enum.StrEnum):
    pending = 'pending'
    succeeded = 'succeeded'
    failed = 'failed'


class Payment(Base):
    __tablename__ = 'payments'

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
    )
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[Currency] = mapped_column(
        Enum(Currency, name='currency', native_enum=False),
        nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    payment_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb")
    )
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus, name="payment_status", native_enum=False),
        nullable=False,
        index=True,
        server_default=PaymentStatus.pending
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        unique=True,
        index=True
    )
    web_hook_url: Mapped[str] = mapped_column(
        String(2048),
        nullable=True
    )
    web_hook_delivered: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
