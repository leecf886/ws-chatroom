const timeFormat = new Intl.DateTimeFormat("zh-CN", { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const dateTimeFormat = new Intl.DateTimeFormat("zh-CN", { dateStyle: "medium", timeStyle: "medium" });

const workspace = document.querySelector("#workspace");
const joinPanel = document.querySelector("#join-panel");
const roomPanel = document.querySelector("#room-panel");
const joinStatus = document.querySelector("#join-status");
const joinStatusText = joinStatus.querySelector("span");
const onlineCount = document.querySelector("#online-count");
const messageLog = document.querySelector("#message-log");

export const joinForm = document.querySelector("#join-form");
export const composeForm = document.querySelector("#compose-form");
export const nicknameInput = document.querySelector("#nickname");
export const messageInput = document.querySelector("#message");

const joinButton = document.querySelector("#join-button");
const sendButton = document.querySelector("#send-button");
const joinError = document.querySelector("#join-error");
const messageError = document.querySelector("#message-error");

export function setJoinState(state) {
    joinStatus.dataset.state = state;
    joinStatusText.textContent = {
        idle: "未连接",
        connecting: "连接中…",
        disconnected: "已断开",
    }[state];
    const connecting = state === "connecting";
    nicknameInput.readOnly = connecting;
    joinButton.disabled = connecting;
}

export function showJoinError(message) {
    joinError.textContent = message;
}

export function showMessageError(message) {
    messageError.textContent = message;
}

export function showJoinForm() {
    messageInput.disabled = true;
    sendButton.disabled = true;
    onlineCount.textContent = "";
    roomPanel.hidden = true;
    joinPanel.hidden = false;
    workspace.classList.remove("in-room");
    nicknameInput.focus();
    nicknameInput.select();
}

export function showChatRoom() {
    joinPanel.hidden = true;
    roomPanel.hidden = false;
    workspace.classList.add("in-room");
    messageInput.disabled = false;
    sendButton.disabled = false;
    showMessageError("");
    messageInput.focus();
    messageLog.scrollTop = messageLog.scrollHeight;
}

function createMessageRow({ nickname, text, created_at: createdAt }, localNickname) {
    const row = document.createElement("article");
    const time = document.createElement("time");
    const author = document.createElement("span");
    const body = document.createElement("p");
    const ownMessage = nickname === localNickname;
    const date = new Date(createdAt);

    row.className = "message";
    row.classList.toggle("own-message", ownMessage);
    time.className = "message-time";
    time.dateTime = createdAt;
    time.textContent = timeFormat.format(date);
    time.title = dateTimeFormat.format(date);
    author.className = "message-author";
    author.textContent = ownMessage ? `${nickname}（我）` : nickname;
    body.className = "message-text";
    body.textContent = text;
    row.append(time, author, body);
    return row;
}

export function showHistory(messages, localNickname) {
    messageLog.replaceChildren(...messages.map((message) => createMessageRow(message, localNickname)));
}

function appendRow(row, follow = false) {
    const nearBottom = messageLog.scrollHeight - messageLog.scrollTop - messageLog.clientHeight <= 32;
    messageLog.append(row);
    if (nearBottom || follow) {
        messageLog.scrollTop = messageLog.scrollHeight;
    }
}

export function appendMessage(message, localNickname) {
    appendRow(createMessageRow(message, localNickname), message.nickname === localNickname);
}

export function appendSystemMessage({ event, nickname, online }) {
    const row = document.createElement("p");
    const description = document.createElement("span");
    row.className = "system-message interface-text";
    description.textContent = `${nickname}${event === "join" ? "加入了" : "离开了"}聊天室`;
    row.append(description);
    appendRow(row);
    onlineCount.textContent = `${online} 人在线`;
}
