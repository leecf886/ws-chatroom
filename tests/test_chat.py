import json
from datetime import datetime
from urllib.parse import urlencode

import pytest
from fastapi import WebSocketDisconnect
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def chat_database(tmp_path, monkeypatch):
    monkeypatch.setenv("CHAT_DB_PATH", str(tmp_path / "chat.db"))


@pytest.fixture
def client(chat_database):
    with TestClient(app) as test_client:
        yield test_client


def chat_url(nickname):
    return f"/ws?{urlencode({'nickname': nickname})}"


def system_event(event, nickname, online):
    return {"type": "system", "event": event, "nickname": nickname, "online": online}


def test_broadcast_and_online_count(client):
    with client.websocket_connect(chat_url(" 小林 ")) as lin:
        assert lin.receive_json() == {"type": "history", "messages": []}
        assert lin.receive_json() == system_event("join", "小林", 1)

        with client.websocket_connect(chat_url("小王")) as wang:
            assert wang.receive_json() == {"type": "history", "messages": []}
            join = system_event("join", "小王", 2)
            assert wang.receive_json() == join
            assert lin.receive_json() == join

            lin.send_json({"text": "  大家好\n欢迎加入  "})
            first = lin.receive_json()
            assert wang.receive_json() == first
            assert first["type"] == "message"
            assert first["nickname"] == "小林"
            assert first["text"] == "大家好\n欢迎加入"
            assert isinstance(first["id"], int)
            timestamp = datetime.strptime(first["created_at"], "%Y-%m-%dT%H:%M:%SZ")
            assert timestamp.isoformat(timespec="seconds") + "Z" == first["created_at"]

            wang.send_json({"text": "你好"})
            reply = wang.receive_json()
            assert lin.receive_json() == reply
            assert reply["type"] == "message"
            assert reply["nickname"] == "小王"
            assert reply["text"] == "你好"
            assert reply["id"] > first["id"]

        assert lin.receive_json() == system_event("leave", "小王", 1)


def test_recent_history_survives_application_restart(chat_database):
    with TestClient(app) as client:
        with client.websocket_connect(chat_url("小林")) as sender:
            assert sender.receive_json() == {"type": "history", "messages": []}
            assert sender.receive_json() == system_event("join", "小林", 1)

            saved_messages = []
            for number in range(103):
                sender.send_json({"text": f"消息 {number}"})
                message = sender.receive_json()
                assert message.pop("type") == "message"
                saved_messages.append(message)

            expected_history = {"type": "history", "messages": saved_messages[-100:]}
            with client.websocket_connect(chat_url("小王")) as newcomer:
                assert newcomer.receive_json() == expected_history
                assert newcomer.receive_json() == system_event("join", "小王", 2)

    with TestClient(app) as restarted_client:
        with restarted_client.websocket_connect(chat_url("小王")) as returning_user:
            assert returning_user.receive_json() == expected_history
            assert returning_user.receive_json() == system_event("join", "小王", 1)
            returning_user.send_json({"text": "我回来了"})
            assert returning_user.receive_json()["id"] > saved_messages[-1]["id"]


def test_duplicate_nickname_rejected_and_released_on_disconnect(client):
    with client.websocket_connect(chat_url("小王")) as observer:
        assert observer.receive_json() == {"type": "history", "messages": []}
        assert observer.receive_json() == system_event("join", "小王", 1)

        with client.websocket_connect(chat_url("小林")) as original:
            assert original.receive_json() == {"type": "history", "messages": []}
            assert original.receive_json() == system_event("join", "小林", 2)
            assert observer.receive_json() == system_event("join", "小林", 2)

            with client.websocket_connect(chat_url(" 小林 ")) as duplicate:
                assert duplicate.receive_json() == {"type": "error", "message": "昵称已被使用"}
                with pytest.raises(WebSocketDisconnect) as disconnect:
                    duplicate.receive_json()
                assert disconnect.value.code == 1008

            original.send_json({"text": "我还在线"})
            message = original.receive_json()
            assert observer.receive_json() == message
            assert message["type"] == "message"
            assert message["nickname"] == "小林"
            assert message["text"] == "我还在线"

        assert observer.receive_json() == system_event("leave", "小林", 1)
        with client.websocket_connect(chat_url("小林")) as rejoined:
            assert rejoined.receive_json()["type"] == "history"
            assert rejoined.receive_json() == system_event("join", "小林", 2)


@pytest.mark.parametrize(
    "url",
    ["/ws", chat_url(" \t "), chat_url("林" * 21)],
    ids=["missing", "blank", "too-long"],
)
def test_invalid_nickname_rejected(client, url):
    with client.websocket_connect(url) as websocket:
        assert websocket.receive_json() == {
            "type": "error",
            "message": "昵称长度须为 1–20 个字符",
        }
        with pytest.raises(WebSocketDisconnect) as disconnect:
            websocket.receive_json()
        assert disconnect.value.code == 1008


@pytest.mark.parametrize(
    ("payload", "error_message"),
    [
        (json.dumps({"text": "  \n  "}), "消息不能为空"),
        (json.dumps({"text": "长" * 501}), "消息不能超过 500 个字符"),
        ('{"text":', "消息格式无效"),
        ('["你好"]', "消息格式无效"),
        ('{}', "消息格式无效"),
        ('{"text":42}', "消息格式无效"),
    ],
    ids=["blank", "too-long", "invalid-json", "non-object", "missing-text", "non-string-text"],
)
def test_invalid_message_leaves_connection_open(client, payload, error_message):
    with client.websocket_connect(chat_url("小林")) as websocket:
        assert websocket.receive_json() == {"type": "history", "messages": []}
        assert websocket.receive_json() == system_event("join", "小林", 1)

        websocket.send_text(payload)
        assert websocket.receive_json() == {"type": "error", "message": error_message}

        websocket.send_json({"text": "发送成功"})
        message = websocket.receive_json()
        assert message["type"] == "message"
        assert message["text"] == "发送成功"
