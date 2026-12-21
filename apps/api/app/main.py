import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.db import Base, SessionLocal, engine
from app.routers import alerts, assistant, auth, kpis, shipments, ws
from app.services import ingestor
from app.services.seed import init_db, seed, seed_users

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as s:
        await init_db(s)
        await seed(s, settings.shipments)
        await seed_users(s)
    task = asyncio.create_task(ingestor.run()) if settings.run_ingestor else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="ColdChain Pulse API", version="0.1.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(shipments.router)
app.include_router(alerts.router)
app.include_router(kpis.router)
app.include_router(assistant.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
