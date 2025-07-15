import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis.asyncio as redis
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

router = APIRouter()

# Redis pub/sub channel name
CHANNEL = "ws_broadcast"

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    r = await redis.from_url(REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)
    try:
        while True:
            message = await websocket.receive_text()
            # Broadcast to all via Redis
            await r.publish(CHANNEL, message)
            # Listen for messages from Redis and send to client
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.1)
            if msg and msg["type"] == "message":
                await websocket.send_text(msg["data"])
    except WebSocketDisconnect:
        await pubsub.unsubscribe(CHANNEL)
        await r.close()
        return
