from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services import live

router = APIRouter()


@router.websocket("/ws/live")
async def ws_live(ws: WebSocket):
    await ws.accept()
    pubsub = live.client.pubsub()
    await pubsub.subscribe(live.CHANNEL)
    try:
        async for msg in pubsub.listen():
            if msg["type"] == "message":
                await ws.send_text(msg["data"])
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(live.CHANNEL)
        await pubsub.aclose()
