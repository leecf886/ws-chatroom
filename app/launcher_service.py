import logging
import re
import socket
from http.client import HTTPException
from ipaddress import ip_address
from threading import Event, Thread
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

import uvicorn

from app.main import app


LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000
REMOTE_CHECK_DEADLINE = 10
LOG = logging.getLogger(__name__)


class LauncherError(Exception):
    """An error the launcher can display in its window."""


def normalize_address(text: str) -> str:
    address = text.strip()
    if not address:
        raise LauncherError("请输入聊天室地址。")

    try:
        parts = urlsplit(address)
        host, port = parts.hostname, parts.port
        if (
            parts.scheme not in {"http", "https"}
            or not host
            or parts.username is not None
            or parts.netloc.endswith(":")
            or port == 0
            or "\\" in address
            or any(char.isspace() or not char.isprintable() for char in address)
        ):
            raise ValueError
        try:
            ip = ip_address(host)
        except ValueError:
            if parts.netloc.startswith("["):
                raise
            host = host.encode("idna").decode("ascii")
            if not all(
                re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
                for label in host.removesuffix(".").split(".")
            ):
                raise ValueError
        else:
            if ip.version == 6:
                host = f"[{host}]"
    except ValueError as error:
        raise LauncherError("请输入有效的 HTTP 或 HTTPS 地址，例如 http://192.168.1.10:8000/。") from error

    netloc = f"{host}:{port}" if port is not None else host
    path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=")
    query = quote(parts.query, safe="!$&'()*+,;=:/?%[]@")
    return urlunsplit((parts.scheme, netloc, path, query, parts.fragment))


class ChatroomRedirects(HTTPRedirectHandler):
    max_redirections = 3

    def __init__(self, follow: bool):
        self.follow = follow

    def redirect_request(self, request, response, code, message, headers, new_url):
        if not self.follow:
            return None
        url = normalize_address(new_url)
        return super().redirect_request(request, response, code, message, headers, url)


def check_chatroom(address: str, *, local: bool = False, timeout: float = 3) -> str:
    """Confirm that the address serves the existing chatroom page."""
    proxy = ProxyHandler({}) if local else ProxyHandler()
    opener = build_opener(proxy, ChatroomRedirects(follow=not local))
    try:
        with opener.open(address, timeout=timeout) as response:
            destination = normalize_address(response.geturl())
            if response.status == 200 and response.headers.get_content_type() == "text/html":
                page = response.read(16_384)
                if b'id="join-form"' in page and b'src="/static/js/main.js"' in page:
                    return destination
    except HTTPError as error:
        error.close()
        raise LauncherError("这个地址未返回聊天室页面，请检查地址。") from error
    except (OSError, HTTPException) as error:
        raise LauncherError("无法访问聊天室，请检查地址和服务状态。") from error
    raise LauncherError("这个地址未返回聊天室页面，请检查地址。")


def remote_chatroom(text: str) -> str:
    return check_chatroom(normalize_address(text))


class LocalChatroom:
    def __init__(self, port: int = LOCAL_PORT):
        self.port = port
        self.address = f"http://{LOCAL_HOST}:{port}/"
        self._server: uvicorn.Server | None = None
        self._thread: Thread | None = None
        self._closing = Event()

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def open(self) -> str:
        try:
            return check_chatroom(self.address, local=True, timeout=0.5)
        except LauncherError:
            if self.running:
                raise LauncherError("本机服务暂未就绪，请稍候重试。") from None

        try:
            listener = socket.create_server((LOCAL_HOST, self.port))
        except OSError as error:
            # A second launcher can take the port between the first check and bind.
            try:
                return self._wait_until_ready(1.5)
            except LauncherError:
                raise LauncherError(f"本机端口 {self.port} 不可用，请检查是否被其他程序占用。") from error

        server = uvicorn.Server(uvicorn.Config(
            app,
            host=LOCAL_HOST,
            port=self.port,
            workers=1,
            loop="asyncio",
            http="h11",
            lifespan="on",
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=2,
        ))
        self._server = server
        if self._closing.is_set():
            listener.close()
            raise LauncherError("启动器正在关闭。")
        self._thread = Thread(target=self._serve, args=(server, listener), daemon=True)
        self._thread.start()
        try:
            return self._wait_until_ready(6, require_owned=True)
        except LauncherError:
            server.should_exit = True
            raise

    def stop(self) -> None:
        self._closing.set()
        if self._server is not None:
            self._server.should_exit = True

    def _wait_until_ready(self, seconds: float, *, require_owned: bool = False) -> str:
        deadline = monotonic() + seconds
        while not self._closing.is_set() and monotonic() < deadline:
            if require_owned and not self.running:
                break
            try:
                return check_chatroom(self.address, local=True, timeout=0.25)
            except LauncherError:
                self._closing.wait(0.1)
        raise LauncherError("本机聊天室启动失败，请检查端口和数据库目录后重试。")

    @staticmethod
    def _serve(server: uvicorn.Server, listener: socket.socket) -> None:
        with listener:
            try:
                server.run(sockets=[listener])
            except (Exception, SystemExit):
                LOG.exception("Local chatroom server failed to start or stopped unexpectedly")
