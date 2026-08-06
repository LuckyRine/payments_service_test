import asyncio
from typing import AsyncIterator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from testcontainers.community.postgres import PostgresContainer

from app.core.db import Base, get_session
from app.main import app


@pytest.fixture(scope="session")
def pg_container():
    """Test Postgres container for full session"""
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as pg:
        yield pg.get_connection_url()

@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine(pg_container: str):
    """create DB schema from model file"""
    eng = create_async_engine(pg_container)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # схема из моделей
    yield eng
    await eng.dispose()

@pytest_asyncio.fixture
async def session(engine) -> AsyncIterator[AsyncSession]:
    """every test rollback db after finish"""
    connection = await engine.connect()
    trans = await connection.begin()
    factory = async_sessionmaker(bind=connection, expire_on_commit=False)
    async with factory() as s:
        yield s
    await trans.rollback()
    await connection.close()

@pytest_asyncio.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """override origin get_session for API tests"""
    async def _override() -> AsyncIterator[AsyncSession]:
        yield session

    app.dependency_overrides[get_session] = _override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()