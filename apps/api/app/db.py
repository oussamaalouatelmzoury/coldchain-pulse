from typing import Annotated
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings


def async_url(url: str) -> str:
    """Adapt a standard Postgres URL (e.g. the one Neon gives) to asyncpg."""
    parts = urlsplit(url)
    scheme = "postgresql+asyncpg" if parts.scheme in ("postgres", "postgresql") else parts.scheme
    query = dict(parse_qsl(parts.query))
    if "sslmode" in query:
        query["ssl"] = query.pop("sslmode")
    query.pop("channel_binding", None)  # not supported by asyncpg
    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


engine = (
    create_async_engine(async_url(settings.database_url), poolclass=NullPool)
    if settings.database_null_pool
    else create_async_engine(async_url(settings.database_url), pool_size=10)
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session():
    async with SessionLocal() as session:
        yield session


# Use as `s: Session` in route handlers
Session = Annotated[AsyncSession, Depends(get_session)]

__all__ = ["AsyncSession", "Base", "Session", "SessionLocal", "async_url", "engine", "get_session"]
