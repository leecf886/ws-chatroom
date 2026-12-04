from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints


class JoinRequest(BaseModel):
    nickname: Annotated[
        str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=20)
    ]


class IncomingMessage(BaseModel):
    text: Annotated[
        str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=500)
    ]


class MessageRecord(BaseModel):
    id: int
    nickname: str
    text: str
    created_at: str


class HistoryMessage(BaseModel):
    type: Literal["history"] = "history"
    messages: list[MessageRecord]


class ChatMessage(MessageRecord):
    type: Literal["message"] = "message"


class SystemMessage(BaseModel):
    type: Literal["system"] = "system"
    event: Literal["join", "leave"]
    nickname: str
    online: int


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    message: str
