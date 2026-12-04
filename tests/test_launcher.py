import asyncio
import json
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from time import monotonic, sleep

import pytest
from websockets import connect

from app.launcher_service import LauncherError, LocalChatroom, normalize_address, remote_chatroom


def available_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def stop(chatroom):
    chatroom.stop()
    deadline = monotonic() + 4
    while chatroom.running and monotonic() < deadline:
        sleep(0.05)
    assert not chatroom.running


@pytest.mark.parametrize(
    "address",
    ["", "192.168.1.10:8000", "https://", "http://bad host/", "http://localhost:65536", "file:///test"],
)
def test_invalid_address(address):
    with pytest.raises(LauncherError, match="请输入"):
        normalize_address(address)


def test_address_normalization():
    assert normalize_address(" http://192.168.1.10:8000 ") == "http://192.168.1.10:8000/"
    assert normalize_address("https://[::1]:8443/") == "https://[::1]:8443/"


def test_unreachable_chatroom():
    with pytest.raises(LauncherError, match="无法访问聊天室"):
        remote_chatroom(f"http://127.0.0.1:{available_port()}/")


class OtherPage(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<html><title>Different site</title></html>")


def test_other_site_and_occupied_local_port():
    with HTTPServer(("127.0.0.1", 0), OtherPage) as other_site:
        worker = Thread(target=other_site.serve_forever)
        worker.start()
        local = LocalChatroom(port=other_site.server_port)
        try:
            with pytest.raises(LauncherError, match="未返回聊天室页面"):
                remote_chatroom(local.address)
            with pytest.raises(LauncherError, match="端口.*不可用"):
                local.open()
            assert not local.running
        finally:
            other_site.shutdown()
            worker.join()


def test_start_reuse_and_restore_chatroom(tmp_path, monkeypatch):
    monkeypatch.setenv("CHAT_DB_PATH", str(tmp_path / "launcher.db"))
    port = available_port()
    local = LocalChatroom(port=port)
    other = LocalChatroom(port=port)
    socket_url = f"ws://127.0.0.1:{port}/ws?nickname=Launcher"

    async def send_message():
        async with connect(socket_url, open_timeout=3) as client:
            assert json.loads(await asyncio.wait_for(client.recv(), timeout=3)) == {"type": "history", "messages": []}
            assert json.loads(await asyncio.wait_for(client.recv(), timeout=3))["online"] == 1
            await client.send('{"text":"Ready"}')
            assert json.loads(await asyncio.wait_for(client.recv(), timeout=3))["text"] == "Ready"

    async def read_history():
        async with connect(socket_url, open_timeout=3) as client:
            history = json.loads(await asyncio.wait_for(client.recv(), timeout=3))
            assert [message["text"] for message in history["messages"]] == ["Ready"]

    try:
        assert local.open() == local.address
        assert remote_chatroom(local.address) == local.address
        assert other.open() == local.address
        assert not other.running
        stop(other)
        assert local.running
        asyncio.run(send_message())
    finally:
        stop(local)

    reopened = LocalChatroom(port=port)
    try:
        assert reopened.open() == local.address
        asyncio.run(read_history())
    finally:
        stop(reopened)
