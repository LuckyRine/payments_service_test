from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.payment import Payment
from app.repositories.base import BaseRepository



class PaymentRepository(BaseRepository[Payment]):
    model = Payment

    async def get_by_id(self, payment_id: UUID) -> Payment | None:
        return await self.get_by_uuid(payment_id)

    async def get_by_idempotency_key(self, idempotency_key: str) -> Payment | None:

        stmt = select(Payment).where(Payment.idempotency_key == idempotency_key)

        result = await self.session.execute(stmt)

        return result.scalar_one_or_none()