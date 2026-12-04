import asyncio
from contextlib import suppress
from typing import Literal

from fastapi import WebSocket, WebSocketDisconnect
from starlette.types import Message

from app.schemas import ChatMessage, SystemMessage


class Connection:
    def __init__(self, websocket: WebSocket) -> None:
        self.websocket = websocket
        self.send_failed: asyncio.Future[None] = asyncio.get_running_loop().create_future()

    async def receive(self) -> Message | None:
        # A failed broadcast must wake the route even if the socket never reports a disconnect.
        receiving = asyncio.create_task(self.websocket.receive())
        try:
            done, _ = await asyncio.wait(
                (receiving, self.send_failed), return_when=asyncio.FIRST_COMPLETED
            )
            return receiving.result() if receiving in done else None
        finally:
            if not receiving.done():
                receiving.cancel()
                with suppress(asyncio.CancelledError):
                    await receiving


class ConnectionManager:
    """Call membership and broadcast methods while holding the room lock."""

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self._connections: dict[str, Connection] = {}

    def has_nickname(self, nickname: str) -> bool:
        return nickname in self._connections

    def add(self, nickname: str, websocket: WebSocket) -> Connection:
        connection = Connection(websocket)
        self._connections[nickname] = connection
        return connection

    def remove(self, nickname: str, connection: Connection) -> None:
        if self._connections.get(nickname) is connection:
            del self._connections[nickname]

    @property
    def online(self) -> int:
        return len(self._connections)

    async def broadcast_system(self, event: Literal["join", "leave"], nickname: str) -> None:
        await self.broadcast(SystemMessage(event=event, nickname=nickname, online=self.online))

    async def broadcast(self, message: ChatMessage | SystemMessage) -> None:
        payload = message.model_dump()
        for nickname, connection in list(self._connections.items()):
            try:
                await connection.websocket.send_json(payload)
            except (WebSocketDisconnect, OSError, RuntimeError):
                self.remove(nickname, connection)
                connection.send_failed.set_result(None)
