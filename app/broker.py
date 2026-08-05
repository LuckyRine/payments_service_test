from faststream.rabbit import RabbitBroker, RabbitQueue

from app.core.config import settings

broker = RabbitBroker(settings.rabbitmq_url)

payments_new = RabbitQueue(settings.payments_new_queue_name, durable=True)

# level timeouts
RETRY_TIMEOUTS_MS = [5_000, 30_000, 60_000]

# 3 queue for 3 retries
payments_retry = [
    RabbitQueue(
        f"{settings.payments_retry_queue_name}.{try_num + 1}",
        durable=True,
        arguments={
            "x-message-ttl": timeout, # retry timeouts
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": settings.payments_new_queue_name, # back to main queue
        },
    )
    for try_num, timeout in enumerate(RETRY_TIMEOUTS_MS)
]

payments_dlq = RabbitQueue(settings.payments_dlq_queue_name, durable=True)