import asyncio
import logging
import signal
from datetime import datetime, timezone

from sqlalchemy import select

from app.broker import broker, payments_new
from app.core.config import settings
from app.core.db import async_session_factory
from app.models.outbox import Outbox, OutboxStatus

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("relay")

async def publish_batch() -> int:
    published = 0
    async with async_session_factory() as session:
        async with session.begin():

            stmt = (
                select(Outbox).
                where(Outbox.status == OutboxStatus.pending).
                order_by(Outbox.created_at).
                limit(settings.outbox_batch_size).
                with_for_update(skip_locked=True)
            )

            result = await session.execute(stmt)

            rows = result.scalars().all()

            for row in rows:
                await broker.publish(row.payload, queue=row.topic, persist=True)
                row.status = OutboxStatus.processed
                row.updated_at = datetime.now(timezone.utc)
                published += 1
        # commit all batch

    return published


async def run():
    await broker.connect()
    await broker.declare_queue(payments_new) # for case: relay starts before consumer

    stop = asyncio.Event()
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    log.info("Relay started")
    try:
        while not stop.is_set():
            try:
                n = await publish_batch()
                if n:
                    log.info(f"Relay Published {n} messages")
            except Exception as e:
                log.exception("Relay Batch Publish Error (%s)", e)

            # gracefully exit wait poll timeout or SIGTERM
            try:
                await asyncio.wait_for(stop.wait(), timeout=settings.outbox_poll_interval)
            except asyncio.TimeoutError:
                pass
    finally:
        await broker.stop()
        log.info("Relay stopped")


if __name__ == "__main__":
    asyncio.run(run())