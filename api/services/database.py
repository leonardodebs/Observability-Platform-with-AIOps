import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from api.models import database


class DatabaseManager:
    def __init__(self):
        self.engine = None
        self.session_factory = None

    def init(self, database_url: str) -> None:
        self.engine = create_async_engine(
            database_url,
            echo=os.getenv("DEBUG", "false").lower() == "true",
            poolclass=NullPool,
            future=True,
        )
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def create_tables(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(database.Base.metadata.create_all)

    async def drop_tables(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(database.Base.metadata.drop_all)

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        if self.engine:
            await self.engine.dispose()


db_manager = DatabaseManager()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with db_manager.get_session() as session:
        yield session


async def init_db() -> None:
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://observeiq:observeiq_secret@localhost:5432/observeiq",
    )
    db_manager.init(database_url)
    await db_manager.create_tables()


async def close_db() -> None:
    await db_manager.close()
