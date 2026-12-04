export function openChatSocket(nickname, { onMessage, onClose }) {
    const { protocol, host } = window.location;
    const scheme = protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${scheme}//${host}/ws?nickname=${encodeURIComponent(nickname)}`);

    socket.addEventListener("message", (event) => onMessage(JSON.parse(event.data)));
    socket.addEventListener("close", onClose);
    return socket;
}

export function sendChatMessage(socket, text) {
    if (socket?.readyState !== WebSocket.OPEN) {
        return false;
    }

    socket.send(JSON.stringify({ text }));
    return true;
}
