from faststream.rabbit import RabbitBroker, RabbitQueue

from app.core.config import settings

broker = RabbitBroker(settings.rabbitmq_url)

payments_new = RabbitQueue(settings.payments_new_queue_name, durable=True)

