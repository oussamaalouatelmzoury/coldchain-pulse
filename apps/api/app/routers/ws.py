from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services import live
from app.services.auth import decode_token

router = APIRouter()


@router.websocket("/ws/live")
async def ws_live(ws: WebSocket, token: str = ""):
    # Browsers cannot send headers on a WebSocket, so the token comes in the query string
    if decode_token(token) is None:
        await ws.close(code=1008)  # policy violation
        return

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
