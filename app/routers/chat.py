from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError

from app.repositories.messages import MessageRepository
from app.schemas import ChatMessage, ErrorMessage, HistoryMessage, IncomingMessage, JoinRequest
from app.services.connections import Connection, ConnectionManager


router = APIRouter()

MESSAGE_ERRORS = {
    "string_too_short": "消息不能为空",
    "string_too_long": "消息不能超过 500 个字符",
}


async def send_error(websocket: WebSocket, message: str) -> None:
    await websocket.send_json(ErrorMessage(message=message).model_dump())


async def reject(websocket: WebSocket, message: str) -> None:
    await send_error(websocket, message)
    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)


@router.websocket("/ws")
async def chat(websocket: WebSocket) -> None:
    connections: ConnectionManager = websocket.app.state.connections
    messages: MessageRepository = websocket.app.state.messages
    connection: Connection | None = None

    try:
        await websocket.accept()
        try:
            nickname = JoinRequest(nickname=websocket.query_params.get("nickname", "")).nickname
        except ValidationError:
            await reject(websocket, "昵称长度须为 1–20 个字符")
            return

        async with connections.lock:
            if connections.has_nickname(nickname):
                await reject(websocket, "昵称已被使用")
                return
            await websocket.send_json(HistoryMessage(messages=messages.recent()).model_dump())
            connection = connections.add(nickname, websocket)
            await connections.broadcast_system("join", nickname)

        while not connection.send_failed.done():
            packet = await connection.receive()
            if packet is None or packet["type"] == "websocket.disconnect":
                break

            async with connections.lock:
                if connection.send_failed.done():
                    break
                try:
                    incoming = IncomingMessage.model_validate_json(packet.get("text") or "")
                except ValidationError as error:
                    error_type = error.errors()[0]["type"]
                    await send_error(websocket, MESSAGE_ERRORS.get(error_type, "消息格式无效"))
                    continue

                saved = messages.save(nickname, incoming.text)
                await connections.broadcast(ChatMessage(**saved.model_dump()))
    except WebSocketDisconnect:
        pass
    finally:
        if connection is not None:
            async with connections.lock:
                connections.remove(nickname, connection)
                await connections.broadcast_system("leave", nickname)
            if connection.send_failed.done():
                with suppress(WebSocketDisconnect, OSError, RuntimeError):
                    await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
