"""Redis pub/sub fan-out so every API replica can push live events to its WebSockets."""

import json

import redis.asyncio as redis

from app.core.config import settings

CHANNEL = "coldchain:live"
client = redis.from_url(settings.redis_url, decode_responses=True)


async def publish(event: dict) -> None:
    await client.publish(CHANNEL, json.dumps(event, default=str))
