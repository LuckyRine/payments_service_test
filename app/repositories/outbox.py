from app.models.outbox import Outbox
from app.repositories.base import BaseRepository


class OutboxRepository(BaseRepository[Outbox]):
    model = Outbox
