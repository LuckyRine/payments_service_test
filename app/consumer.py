import asyncio
import logging
import random
import uuid
from datetime import datetime, timezone

import httpx
from faststream import FastStream
from faststream.rabbit import RabbitMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.broker import broker, payments_new, payments_retry, payments_dlq
from app.core.db import async_session_factory
from app.models.payment import PaymentStatus, Payment
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("consumer")

MAX_MESSAGE_RETRIES = len(payments_retry)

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
        if payment.web_hook_delivered:
            # Idempotent consumer
            log.info("payment %s already %s, skip (duplicate)", payment_id, payment.status)
            return None
        else:
            log.info("payment %s processed but web_hook not delivered -> retry delivery", payment_id)
            return payment

    result_status = await emulate_gateway_call()

    payment.status = result_status
    payment.updated_at = datetime.now(timezone.utc)
    await session.commit()

    log.info("payment %s processed -> %s", payment_id, result_status)
    return payment

async def post_once(client: httpx.AsyncClient, url: str, payload: dict) -> None:
    try:
        resp = await client.post(url, json=payload, timeout=settings.webhook_timeout)
    except httpx.HTTPError as e:
        raise Exception(f"network error: {e}") from e
    if resp.status_code >= 300:
        raise Exception(f"status {resp.status_code}")


async def send_web_hook(payment: Payment) -> None:
    log.info("sending web_hook payment %s", payment.id)

    payload = {
        "payment_id": str(payment.id),
        "status": payment.status,
        "amount": str(payment.amount),
        "currency": payment.currency.value,
        "created_at": payment.created_at.isoformat(),
        "updated_at": payment.updated_at.isoformat()
    }

    retries = settings.webhook_max_retries
    async with httpx.AsyncClient() as client:
        for retry_num in range(1, retries + 1):

            try:
                await post_once(client, payment.web_hook_url, payload)
                log.info("webhook delivered for %s", payment.id)
                return
            except Exception as e:
                if retry_num == retries:
                    log.info("web_hook send FAILED  for %s - %s, sent to retry queue", payment.id, e)
                    raise
                delay = settings.webhook_backoff_base * (2 ** (retry_num - 1))
                log.info("web_hook send error for %s - %s",payment.id, e)
                await asyncio.sleep(delay)


async def schedule_retry_or_dlq(body: dict, message: RabbitMessage, reason: str) -> None:
    retry = int(message.headers.get("x-retry-count", 0))
    if retry >= MAX_MESSAGE_RETRIES:
        await broker.publish(
            body,
            queue=settings.payments_dlq_queue_name,
            persist=True,
            headers={"x-retry-count": retry, "x-error": reason},
        )
        log.error("payment %s sent to DLQ, reason: (%s)",body.get("payment_id"), reason)
    else:
        retry_num = retry + 1
        await broker.publish(
            body,
            queue=f"{settings.payments_retry_queue_name}.{retry_num}",
            persist=True,
            headers={"x-retry-count": retry_num, "x-error": reason},
        )
        log.info("payment %s sent to retry, reason (%s)", body.get("payment_id"), reason)


app = FastStream(broker)

@app.after_startup
async def declare_topology() -> None:
    # declare retry queue
    # declare dlq queue
    # no consume
    for q in payments_retry:
        await broker.declare_queue(q)
    await broker.declare_queue(payments_dlq)

@broker.subscriber(payments_new)
async def handle_payment(body: dict, message: RabbitMessage) -> None:
    payment_id = body["payment_id"]
    log.debug("handle_payment start payment %s", payment_id)
    async with async_session_factory() as session:
        try:
            payment = await process_payment(session, payment_id)
            if payment is None:
                return

            await send_web_hook(payment)
            payment.web_hook_delivered = True
            await session.commit()
        except Exception as e:
            await schedule_retry_or_dlq(body, message, reason=str(e))
    log.debug("handle_payment stop payment %s", payment_id)
