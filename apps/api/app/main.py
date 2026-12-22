import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db import Base, SessionLocal, engine
from app.routers import alerts, assistant, auth, kpis, shipments, ws
from app.services import ingestor, retention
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
    tasks = (
        [asyncio.create_task(ingestor.run()), asyncio.create_task(retention.run())]
        if settings.run_ingestor
        else []
    )
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="ColdChain Pulse API", version="0.1.0", lifespan=lifespan)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_methods=["*"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Total-Count"],  # the alert history reads it
    )

app.include_router(auth.router)
app.include_router(shipments.router)
app.include_router(alerts.router)
app.include_router(kpis.router)
app.include_router(assistant.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
