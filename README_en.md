# Multiuser Chat System

This project provides a public chat room. Users can join from different browser tabs on the same computer or from other computers on the local network.

## Features

- Users enter a nickname in the browser to join the chat room.
- When a user sends a text message, all online users receive it in real time. The page shows the sender's nickname, the message, and the time it was sent.
- When a user joins, the page shows the 100 most recent messages in the order they were sent. If the server uses the same SQLite file after a restart, users can see their saved messages when they rejoin.
- When users join or leave, the page shows a system notice and updates the online count.

## Implementation

- The browser page uses HTML, CSS, and vanilla JavaScript to display the nickname form, the message list, and the online count. JavaScript uses the current page address to connect to the server's `/ws` endpoint and exchanges JSON over WebSocket. [Page source](app/static/index.html)
- FastAPI serves the home page and static assets. The WebSocket route uses Pydantic to validate nicknames and messages. When a user joins, the route reads and sends the latest chat history. [Application entry point](app/main.py) · [WebSocket route](app/routers/chat.py)
- The server uses Python's standard library module `sqlite3` to save the message ID, nickname, text, and timestamp in SQLite. After saving a message, the server broadcasts it to all active connections registered in memory. The server uses that list to update the online count when users join or leave. [Message storage](app/repositories/messages.py) · [Connection management](app/services/connections.py)
- The Windows launcher uses Tkinter for its window. PyInstaller bundles the Python runtime, server, and web assets into one `.exe` file. Both launcher modes open the chat page in the default browser. [Launcher source](app/launcher.py)

## Start the Chat Room

### Start with Python

Use Python 3.11 or later and run these commands from the project root.

```powershell
python -m pip install -e .
python -m app
```

The server listens on `127.0.0.1:8000` by default. Once it starts, open the local address in your browser and follow the chat instructions below. Press `Ctrl+C` in the terminal running the server to stop it. [Open the local chat room](http://127.0.0.1:8000/)

### Windows Launcher

Double-click `dist/ws-chatroom.exe` and choose a mode.

| Mode | Steps |
| --- | --- |
| Local (本机) | Select **Local (本机)** and click **Enter (进入)**. The launcher opens the chat room already running on the computer or starts the local server and then opens the page. |
| Enter Address (输入地址) | Select **Enter Address (输入地址)**, enter a full HTTP or HTTPS address such as `http://192.168.1.10:8000/`, and click **Enter (进入)**. |

The launcher opens the page in your default browser, where you enter your nickname.

To build the `.exe`, use a Python environment with Tkinter on Windows and run these commands from the project root. The build produces `dist/ws-chatroom.exe`.

```powershell
python -m pip install -e ".[windows-build]"
python -m PyInstaller --noconfirm ws-chatroom.spec
```

### Use on a Local Network

1. Run this command on the computer hosting the chat room.

   ```powershell
   python -m app --host 0.0.0.0 --port 8000
   ```

2. On another computer on the same local network, open the server's local network address in a browser, such as `http://192.168.1.10:8000/`. You can also select **Enter Address (输入地址)** in the Windows launcher and enter the same address.
3. Each user enters a different nickname on the page and clicks **Join Chat (加入聊天室)**.

## Using the Chat Room

1. Enter a nickname of 1–20 characters and click **Join Chat (加入聊天室)**. Each online user uses a different nickname.
2. Enter a message of 1–500 characters, then click **Send (发送)** or press `Enter`. Press `Shift+Enter` to insert a line break.
3. Close or refresh the page to leave. To join again, open the page, enter a nickname, and click **Join Chat (加入聊天室)**.

## Screenshots

### Two Users Exchange Messages

Open the same chat room in two browser tabs and join as Xiaolin and Xiaowang. Each user sends one message. Both pages show both messages and an online count of 2.

![Xiaolin's chat page shows two messages and two users online](docs/screenshots/01-broadcast-lin.jpg)

![Xiaowang's chat page shows the same two messages and two users online](docs/screenshots/02-broadcast-wang.jpg)

### Leave and Rejoin

After Xiaowang refreshes the page, Xiaolin's page shows that Xiaowang has left and the online count drops to 1.

![Xiaolin's chat page shows that Xiaowang has left and one user is online](docs/screenshots/04-leave.jpg)

When Xiaowang rejoins with the same nickname, the page loads the two earlier messages and the online count returns to 2.

![Xiaowang sees the two earlier messages and two users online after rejoining](docs/screenshots/05-refresh-history.jpg)

### View Chat History After a Server Restart

Restart the server with the same SQLite file. When Xiaowang rejoins, the page shows the two earlier messages in their original order.

![Xiaowang sees the original two messages after the server restarts](docs/screenshots/06-restart-history.jpg)

## Automated Tests

Install the test dependencies and run the tests from the project root.

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
```

[Test output from the first release](docs/screenshots/07-pytest.jpg)
