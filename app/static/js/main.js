import { openChatSocket, sendChatMessage } from "./socket.js";
import {
    appendMessage, appendSystemMessage, composeForm, joinForm, messageInput, nicknameInput,
    setJoinState, showChatRoom, showHistory, showJoinError, showJoinForm, showMessageError,
} from "./ui.js";

let socket = null;
let joined = false;
let joinError = "";

function handleMessage(payload, nickname) {
    switch (payload.type) {
        case "history":
            showHistory(payload.messages, nickname);
            joined = true;
            showChatRoom();
            break;
        case "message":
            appendMessage(payload, nickname);
            break;
        case "system":
            appendSystemMessage(payload);
            break;
        case "error":
            if (joined) {
                showMessageError(payload.message);
            } else {
                joinError = payload.message;
                showJoinError(joinError);
            }
            break;
    }
}

function handleClose() {
    const feedback = joinError || (joined ? "连接已断开，请重新加入。" : "无法连接聊天室，请重试。");
    socket = null;
    joined = false;
    setJoinState("disconnected");
    showJoinForm();
    showJoinError(feedback);
}

joinForm.addEventListener("submit", (event) => {
    event.preventDefault();
    if (socket !== null) {
        return;
    }

    const nickname = nicknameInput.value.trim();
    if (!nickname || [...nickname].length > 20) {
        showJoinError("昵称长度须为 1–20 个字符");
        nicknameInput.focus();
        return;
    }

    joinError = "";
    showJoinError("");
    setJoinState("connecting");
    try {
        socket = openChatSocket(nickname, {
            onMessage: (payload) => handleMessage(payload, nickname),
            onClose: handleClose,
        });
    } catch {
        handleClose();
    }
});

composeForm.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!joined) {
        return;
    }

    const text = messageInput.value.trim();
    if (!text || [...text].length > 500) {
        showMessageError(text ? "消息不能超过 500 个字符" : "消息不能为空");
        messageInput.focus();
        return;
    }

    if (sendChatMessage(socket, text)) {
        messageInput.value = "";
        showMessageError("");
        messageInput.focus();
    } else {
        showMessageError("连接已断开，请重新加入。");
    }
});

messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
        event.preventDefault();
        composeForm.requestSubmit();
    }
});
