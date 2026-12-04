# 多人聊天系统

[English](README_en.md)

本项目提供一个公共聊天室。用户可以从同一台电脑上的不同浏览器标签页加入，也可以从局域网内的其他电脑加入。

## 项目功能

- 用户在浏览器中填写昵称后加入聊天室。
- 用户发送文字消息后，所有在线用户实时收到消息。页面显示发送者的昵称、消息内容和发送时间。
- 用户加入时，页面按发送顺序显示最近 100 条聊天记录。服务重启后继续使用同一个 SQLite 文件，用户重新加入时可以查看已保存的消息。
- 用户加入或离开时，页面显示系统提示并更新在线人数。

## 实现方式

- 浏览器页面使用 HTML、CSS 和原生 JavaScript 显示昵称表单、消息列表和在线人数。JavaScript 根据当前页面地址连接服务端的 `/ws`，通过 WebSocket 收发 JSON。[页面代码](app/static/index.html)
- FastAPI 提供首页和静态资源。WebSocket 路由使用 Pydantic 校验昵称和消息。用户加入时，路由读取并发送最近的聊天记录。[应用入口](app/main.py) · [WebSocket 路由](app/routers/chat.py)
- 服务端使用 Python 标准库 `sqlite3` 将消息编号、昵称、正文和发送时间保存到 SQLite。服务端写入消息后，向内存中登记的在线连接广播消息。用户加入或离开时，服务端根据连接列表更新在线人数。[消息存储](app/repositories/messages.py) · [连接管理](app/services/connections.py)
- Windows 启动器使用 Tkinter 显示窗口。PyInstaller 将 Python 运行环境、服务端和网页资源打包到同一个 `.exe`。两种启动器模式都在默认浏览器中打开聊天页面。[启动器代码](app/launcher.py)

## 启动方式

### Python 启动

使用 Python 3.11 或更新版本，在项目根目录运行以下命令。

```powershell
python -m pip install -e .
python -m app
```

服务默认监听 `127.0.0.1:8000`。启动后用浏览器打开本机地址，再按下文的步骤加入聊天室。在运行服务的终端按 `Ctrl+C` 可以停止服务。[打开本机聊天室](http://127.0.0.1:8000/)

### Windows 启动器

双击 `dist/ws-chatroom.exe`，选择一种模式。

| 模式 | 操作 |
| --- | --- |
| 本机 | 选择「本机」，点击「进入」。启动器会打开本机正在运行的聊天室，或启动本机服务后打开页面。 |
| 输入地址 | 选择「输入地址」，填写完整的 HTTP 或 HTTPS 地址，例如 `http://192.168.1.10:8000/`，再点击「进入」。 |

启动器在默认浏览器中打开网页，用户在网页中填写昵称。

如需生成 `.exe`，在 Windows 上使用带 Tkinter 的 Python 环境，在项目根目录运行以下命令。打包产物位于 `dist/ws-chatroom.exe`。

```powershell
python -m pip install -e ".[windows-build]"
python -m PyInstaller --noconfirm ws-chatroom.spec
```

### 局域网使用

1. 在提供聊天室服务的电脑上运行以下命令。

   ```powershell
   python -m app --host 0.0.0.0 --port 8000
   ```

2. 在同一局域网的其他电脑上，用浏览器打开服务端的局域网地址，例如 `http://192.168.1.10:8000/`。也可以在 Windows 启动器中选择「输入地址」，填写同一个地址。
3. 各用户在网页中填写不同的昵称，点击「加入聊天室」。

## 聊天操作

1. 在昵称框中输入 1–20 个字符，点击「加入聊天室」。每位在线用户使用不同的昵称。
2. 在消息框中输入 1–500 个字符，点击「发送」或按 `Enter`。按 `Shift+Enter` 可以换行。
3. 关闭或刷新页面即可离开。再次打开页面后，填写昵称并点击「加入聊天室」。

## 图片演示

### 两个用户收发消息

在两个浏览器标签页中打开同一个聊天室，分别用「小林」和「小王」加入。两人各发一条消息，两个页面都显示这两条消息和「2 人在线」。

![小林的聊天页面显示两条消息和 2 人在线](docs/screenshots/01-broadcast-lin.jpg)

![小王的聊天页面显示相同的两条消息和 2 人在线](docs/screenshots/02-broadcast-wang.jpg)

### 离开后重新加入

小王刷新页面后，小林的页面显示小王离开，在线人数降到 1。

![小林的聊天页面显示小王离开的提示和 1 人在线](docs/screenshots/04-leave.jpg)

小王用原昵称重新加入后，页面加载之前的两条消息，在线人数回到 2。

![小王重新加入后看到之前的两条消息和 2 人在线](docs/screenshots/05-refresh-history.jpg)

### 服务重启后查看聊天记录

使用同一个 SQLite 文件重启服务。小王重新加入后，页面按原顺序显示之前的两条消息。

![服务重启后小王看到原来的两条消息](docs/screenshots/06-restart-history.jpg)

## 自动化测试

在项目根目录安装测试依赖并运行测试。

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
```

[首版测试输出](docs/screenshots/07-pytest.jpg)
