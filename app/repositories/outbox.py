from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.outbox import Outbox
from app.repositories.base import BaseRepository


class OutboxRepository(BaseRepository[Outbox]):
    model = Outbox
