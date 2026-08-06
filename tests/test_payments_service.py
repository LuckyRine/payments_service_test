import asyncio
import uuid

import pytest
import pytest_asyncio

from app.core.uow import UnitOfWork
from app.models.outbox import Outbox, OutboxStatus
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import PaymentCreate
from app.services.payments import PaymentService

@pytest_asyncio.fixture
async def uow(session) -> UnitOfWork:
    return UnitOfWork(session)

@pytest_asyncio.fixture
async def service(uow) -> PaymentService:
    return PaymentService(uow)

def _make_data(**over):
    base = dict(
        amount="100.50",
        currency="RUB",
        description="string",
        metadata={"k": "v"},
        web_hook_url="https://postman-echo.com/post",
    )
    base.update(over)
    return PaymentCreate(**base)

@pytest.mark.asyncio
async def test_create_payment_writes_payment_and_outbox(service, uow):

    payment, created = await service.create_payment(_make_data(), "key-1")
    assert created is True

    rows = await uow.outbox.list(10, 0)
    assert len(rows) == 1
    assert rows[0].payload["payment_id"] == str(payment.id)

@pytest.mark.asyncio
async def test_idempotency_key(service, uow):

    payment, created = await service.create_payment(_make_data(amount="100.00"), "key-1")
    assert created is True

    payment, created = await service.create_payment(_make_data(amount="200.00"), "key-1")
    assert created is False

    count = await uow.payments.count()
    assert count == 1

@pytest.mark.asyncio
async def test_schema_amount_positive():
    with pytest.raises(ValueError):
        _make_data(amount="-5.00")