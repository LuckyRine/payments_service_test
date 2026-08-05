from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError as IdempotencyKeyError

from app.core.uow import UnitOfWork
from app.models.outbox import Outbox
from app.models.payment import Payment, PaymentStatus
from app.repositories.outbox import OutboxRepository
from app.repositories.payment import PaymentRepository
from app.schemas.payment import PaymentCreate


class PaymentService:

    def __init__(self, uow: UnitOfWork):
        self.uow = uow


    async def get_payment_by_idempotency_key(
            self,
            idempotency_key: str
    ) -> Payment | None:

        return await self.uow.payments.get_by_idempotency_key(idempotency_key)

    async def get_payment_by_id(
            self,
            id: UUID
    ) -> Payment | None:

        return await self.uow.payments.get_by_uuid(id)

    async def create_payment(
            self,
            data: PaymentCreate,
            idempotency_key: str
    ) -> tuple[Payment, bool]:

        existing = await self.get_payment_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing, False

        payment = Payment(
            amount=data.amount,
            currency=data.currency,
            description=data.description,
            payment_metadata=data.metadata,
            web_hook_url=str(data.web_hook_url),
            idempotency_key=idempotency_key,
            status=PaymentStatus.pending,
        )
        await self.uow.payments.add(payment)

        outbox = Outbox(
            topic="payments.new",
            payload={"payment_id": str(payment.id)},
        )
        await self.uow.outbox.add(outbox)

        try:
            await self.uow.commit()

        except IdempotencyKeyError:
            await self.uow.rollback()
            existing = await self.get_payment_by_idempotency_key(idempotency_key)
            if existing is not None:
                return existing, False
            else:
                raise

        return payment, True

