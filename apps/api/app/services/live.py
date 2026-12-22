"""Redis pub/sub fan-out so every API replica can push live events to its WebSockets."""

import json

import redis.asyncio as redis

from app.core.config import settings

CHANNEL = "coldchain:live"
client = redis.from_url(settings.redis_url, decode_responses=True)


async def publish(event: dict) -> None:
    await client.publish(CHANNEL, json.dumps(event, default=str))


async def publish_many(events: list[dict]) -> None:
    """Many events in one round trip to Redis."""
    if not events:
        return
    async with client.pipeline(transaction=False) as pipe:
        for event in events:
            pipe.publish(CHANNEL, json.dumps(event, default=str))
        await pipe.execute()
