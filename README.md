# 多人聊天系统

多人聊天系统提供一个公共聊天室。用户输入昵称即可加入，浏览器通过 WebSocket 实时收发文字消息。服务端使用 Python、FastAPI 和 SQLite，前端使用 HTML、CSS 和原生 JavaScript。新消息保存后广播给所有在线用户，用户加入时加载最近 100 条消息。

## 安装

在项目根目录使用 Python 3.11 或更新版本。以下是在 PowerShell 中用 Conda 安装的示例。

```powershell
conda create -n ws-chatroom python=3.12
conda activate ws-chatroom
python -m pip install -e ".[dev]"
```

已有 `ws-chatroom` 环境时，可以直接激活并安装。用 Conda 的 `--prefix` 创建的环境可以按完整目录激活。只需运行聊天室时，可以省略 `[dev]`。

## 运行

在项目根目录激活安装了依赖的环境，再启动聊天室。

```powershell
conda activate ws-chatroom
python -m app
```

启动后打开 [本地聊天室](http://127.0.0.1:8000/)，输入昵称即可加入。在运行服务的终端按 `Ctrl+C` 停止。

`python -m app` 默认监听 `127.0.0.1:8000`，使用单个服务进程。若端口已被占用，可以执行 `python -m app --port 8001`，并在浏览器打开 `http://127.0.0.1:8001/`。用 `python -m app --help` 查看参数。

原来的 Uvicorn 命令也可以直接运行。

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

首次启动会自动创建 `data/chat.db`。如需用独立数据库演示，在启动前设置 `$env:CHAT_DB_PATH = "data/demo.db"`。重启时继续使用同一路径，即可读取原来的聊天记录。

## Windows 启动器

双击打包后的 `dist/ws-chatroom.exe`，选择一种方式并点击「进入」。

- **本机**会打开本机聊天室，需要时自动启动服务。如果由启动器启动了服务，请在聊天期间保留启动器窗口。退出启动器后，该服务会停止。
- **输入地址**会打开指定的聊天室，例如 `http://192.168.1.10:8000/`。地址格式错误或服务无法访问时，地址框下会显示提示，修改后可重试。

进入后，在默认浏览器中输入昵称并加入。用 `.exe` 启动的本机服务默认将聊天记录保存在 `%LOCALAPPDATA%\WSChatroom\chat.db`，也可用 `CHAT_DB_PATH` 指定文件。

在源码目录中可用 `python -m app.launcher` 运行启动器。要在 Windows 上重新打包，请在带 Tkinter 的项目 Python 环境中执行以下命令。

```powershell
python -m pip install -e ".[windows-build]"
python -m PyInstaller --noconfirm ws-chatroom.spec
```

## 跨电脑加入

在提供聊天室服务的电脑上启动服务。

```powershell
python -m app --host 0.0.0.0 --port 8000
```

同一局域网内的其他电脑可用浏览器打开服务端的实际局域网 IP 和端口，例如 `http://192.168.1.10:8000/`。演示前确认服务端的防火墙允许局域网访问该端口。

使用 Windows 启动器时，选择「输入地址」并填写同一个局域网地址即可。

## 测试

```powershell
python -m pytest -q
```

用例使用临时 SQLite 数据库，覆盖双向广播、在线人数变化、历史恢复、重名拒绝、非法输入，以及启动器地址校验、本机服务启动与复用。

## 浏览器演示

1. 打开两个标签页，用“小林”和“小王”分别加入。同一个标签页可以看到另一个用户的加入提示，两个页面都显示“2 人在线”。
2. 两个标签页各发一条消息，确认两个页面都实时显示这两条消息。
3. 打开第三个标签页，尝试用已在线的“小林”加入，确认页面提示“昵称已被使用”。
4. 刷新“小王”的标签页。观察“小林”页面出现离开提示并显示“1 人在线”。让“小王”重新加入，确认两条消息恢复，且在线人数回到 2。
5. 在运行服务的终端按 `Ctrl+C`，确认浏览器显示断开。使用同一条启动命令和同一个数据库重新启动服务，从昵称表单重新加入，确认之前的两条消息仍在。

## 验证截图

| 验证内容 | 截图 |
| --- | --- |
| 两个标签页各发送一条消息，双方都收到两条消息，在线人数为 2 | [小林视角](docs/screenshots/01-broadcast-lin.jpg)、[小王视角](docs/screenshots/02-broadcast-wang.jpg) |
| 第三个标签页尝试重名加入，页面提示“昵称已被使用” | [重名提示](docs/screenshots/03-duplicate-nickname.jpg) |
| 小王刷新时，小林看到离开提示，在线人数降为 1 | [离开提示](docs/screenshots/04-leave.jpg) |
| 小王刷新后重新加入，恢复两条消息，在线人数回到 2 | [刷新后恢复](docs/screenshots/05-refresh-history.jpg) |
| 使用同一个 SQLite 文件重启服务，小王重新加入后仍能看到两条消息 | [重启后恢复](docs/screenshots/06-restart-history.jpg) |
| 自动化测试 12 个用例全部通过 | [pytest 输出](docs/screenshots/07-pytest.jpg) |

- [开发交接](AGENTS.md)
- [实现范围与注意事项](NOTES.md)
