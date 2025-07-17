import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis.asyncio as redis
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

router = APIRouter()

# Redis pub/sub channel name
CHANNEL = "ws_broadcast"


# Store connected clients
from typing import Set
from asyncio import create_task, gather, Lock

clients: Set[WebSocket] = set()
clients_lock = Lock()

async def broadcast_to_clients(message: str):
    async with clients_lock:
        to_remove = set()
        for client in clients:
            try:
                await client.send_text(message)
            except Exception:
                to_remove.add(client)
        for client in to_remove:
            clients.remove(client)

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    async with clients_lock:
        clients.add(websocket)
    r = await redis.from_url(REDIS_URL, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)

    async def listen_redis():
        try:
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg and msg["type"] == "message":
                    await broadcast_to_clients(msg["data"])
        except Exception:
            pass

    redis_task = create_task(listen_redis())
    try:
        while True:
            message = await websocket.receive_text()
            # Broadcast to all via Redis
            await r.publish(CHANNEL, message)
    except WebSocketDisconnect:
        pass
    finally:
        redis_task.cancel()
        await pubsub.unsubscribe(CHANNEL)
        await r.close()
        async with clients_lock:
            clients.discard(websocket)
