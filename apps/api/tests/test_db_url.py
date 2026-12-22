from app.db import async_url


def test_neon_url_is_adapted_for_asyncpg():
    url = "postgresql://u:p@ep-x.neon.tech/neondb?sslmode=require&channel_binding=require"
    assert async_url(url) == "postgresql+asyncpg://u:p@ep-x.neon.tech/neondb?ssl=require"


def test_asyncpg_url_is_left_alone():
    url = "postgresql+asyncpg://coldchain:coldchain@localhost:5432/coldchain"
    assert async_url(url) == url
