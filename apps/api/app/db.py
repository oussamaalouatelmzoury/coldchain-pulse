from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings

engine = (
    create_async_engine(settings.database_url, poolclass=NullPool)
    if settings.database_null_pool
    else create_async_engine(settings.database_url, pool_size=10)
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session():
    async with SessionLocal() as session:
        yield session


# Use as `s: Session` in route handlers
Session = Annotated[AsyncSession, Depends(get_session)]

__all__ = ["AsyncSession", "Base", "Session", "SessionLocal", "engine", "get_session"]
