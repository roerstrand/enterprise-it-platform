from dotenv import load_dotenv
load_dotenv()

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from typing import AsyncGenerator

from contextlib import asynccontextmanager

from shared.database import model_registry
from shared.database.database_url import get_database_url

engine = create_async_engine(get_database_url())

SessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        await db.close()

get_db_context = asynccontextmanager(get_db)
