import asyncio
import logging
import random
import uuid
from datetime import datetime, timezone

from faststream import FastStream
from sqlalchemy.ext.asyncio import AsyncSession

from app.broker import broker, payments_new
from app.core.db import async_session_factory
from app.models.payment import PaymentStatus, Payment
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("consumer")


async def emulate_gateway_call() -> PaymentStatus:
    """Emulate payment processing."""
    delay = random.uniform(settings.process_min_seconds, settings.process_max_seconds)
    await asyncio.sleep(delay)

    if random.random() < settings.process_failure_rate:
        return PaymentStatus.failed
    return PaymentStatus.succeeded



async def process_payment(session: AsyncSession, payment_id: uuid.UUID) -> Payment | None:

    log.info("payment processing %s", payment_id)

    payment = await session.get(Payment, payment_id, with_for_update=True)

    if payment is None:
        log.warning("payment %s not found, dropping message", payment_id)
        return None

    if payment.status != PaymentStatus.pending:
        # Idempotent consumer
        log.info("payment %s already %s, skip (duplicate)", payment_id, payment.status)
        return None

    result_status = await emulate_gateway_call()

    payment.status = result_status
    payment.updated_at = datetime.now(timezone.utc)
    await session.commit()

    log.info("payment %s processed -> %s", payment_id, result_status)
    return payment

app = FastStream(broker)

@broker.subscriber(payments_new)
async def handle_payment(msg: dict) -> None:
    payment_id = msg["payment_id"]
    async with async_session_factory() as session:
        await process_payment(session, payment_id)