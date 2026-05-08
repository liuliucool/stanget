from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active: dict[int, set[WebSocket]] = {}

    async def connect(self, task_id: int, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(task_id, set()).add(ws)

    def disconnect(self, task_id: int, ws: WebSocket):
        if task_id in self.active:
            self.active[task_id].discard(ws)
            if not self.active[task_id]:
                del self.active[task_id]

    async def broadcast(self, task_id: int, message: dict):
        if task_id not in self.active:
            return
        dead = []
        for ws in self.active[task_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active[task_id].discard(ws)


manager = ConnectionManager()


@router.websocket("/analysis/{task_id}")
async def ws_analysis(websocket: WebSocket, task_id: int):
    await manager.connect(task_id, websocket)
    try:
        while True:
            # Keep connection alive, ignore client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(task_id, websocket)


async def broadcast_status(task_id: int, message: dict):
    await manager.broadcast(task_id, message)


# ---------------------------------------------------------------------------
# Collection progress WebSocket
# ---------------------------------------------------------------------------

_collection_ws_clients: set[WebSocket] = set()  # type: ignore[assignment]


@router.websocket("/collectors")
async def ws_collectors(websocket: WebSocket):
    await websocket.accept()
    _collection_ws_clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        _collection_ws_clients.discard(websocket)


async def broadcast_collection_event(event: dict):
    """Broadcast a collection event to all connected WS clients."""
    dead: list[WebSocket] = []
    for ws in _collection_ws_clients:
        try:
            await ws.send_json(event)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _collection_ws_clients.discard(ws)
