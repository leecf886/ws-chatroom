from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from os import getenv
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.repositories.messages import DEFAULT_DB_PATH, MessageRepository
from app.routers import chat, pages
from app.services.connections import ConnectionManager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db_path = getenv("CHAT_DB_PATH")
    messages = MessageRepository(Path(db_path) if db_path else DEFAULT_DB_PATH)
    messages.initialize()
    app.state.messages = messages
    app.state.connections = ConnectionManager()
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(pages.router)
app.include_router(chat.router)
app.mount("/static", StaticFiles(directory=pages.STATIC_DIR), name="static")
