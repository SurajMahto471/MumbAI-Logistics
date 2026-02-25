from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect


router = APIRouter()


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast_decision(self, payload: Dict[str, Any]) -> None:
        """
        Broadcast a DecisionLog instance to all connected clients.
        """
        if not self.active_connections:
            return
        for connection in list(self.active_connections):
            try:
                await connection.send_json(payload)
            except Exception:
                self.disconnect(connection)


manager = ConnectionManager()


@router.websocket("/ws/decisions")
async def decisions_stream(websocket: WebSocket) -> None:
    """
    WebSocket endpoint streaming decision intelligence to dashboards.

    The server is push-only; the client may send small heartbeat messages
    which are ignored by the backend.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive; ignore incoming data.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


__all__ = ["router", "manager"]

