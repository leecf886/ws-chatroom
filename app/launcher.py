import logging
import tkinter as tk
import webbrowser
from queue import Empty, SimpleQueue
from threading import Thread
from time import monotonic
from tkinter.font import Font

from app.launcher_service import (
    REMOTE_CHECK_DEADLINE,
    LauncherError,
    LocalChatroom,
    remote_chatroom,
)


CANVAS = "#1f2123"
FRAME = "#141618"
PAPER = "#f0f0f2"
INK = "#191b1e"
RULE = "#adafb4"
AMBER = "#ffb829"
ERROR = "#9c251f"
FONT = "Microsoft YaHei UI"
LOG = logging.getLogger(__name__)


class LauncherWindow:
    def __init__(self, window: tk.Tk):
        self.window = window
        self.local = LocalChatroom()
        self.closing = False
        self.mode = tk.StringVar(value="local")
        self.address = tk.StringVar()

        window.title("公共聊天室启动器")
        window.configure(background=CANVAS)
        window.minsize(520, 1)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self.close)
        window.bind("<Return>", lambda event: self.enter())

        panel = tk.Frame(window, background="#2c2e31", highlightthickness=1, highlightbackground=RULE)
        panel.pack(fill="both", expand=True, padx=16, pady=16)
        header = tk.Frame(panel, background=FRAME)
        header.pack(fill="x", padx=3, pady=(3, 0))
        tk.Frame(header, background=AMBER, width=5, height=27).pack(side="left", padx=(17, 11))
        title = "公共聊天室"
        self.title_font = Font(root=window, family=FONT, size=22, weight="bold", slant="italic")
        title_canvas = tk.Canvas(
            header, background=FRAME, highlightthickness=0, borderwidth=0,
            width=self.title_font.measure(title) + 8, height=self.title_font.metrics("linespace") + 5,
        )
        # Match the shadow offsets and colors of .panel-title in styles.css.
        for x, y, color in (
            (3, 3, "#000000"), (2, 2, "#787b82"), (1, 1, "#abb0b6"), (0, -1, "#ffffff"), (0, 0, "#f7f7f9"),
        ):
            title_canvas.create_text(2 + x, 1 + y, anchor="nw", text=title, font=self.title_font, fill=color)
        title_canvas.pack(side="left", pady=14)

        form = tk.Frame(panel, background=PAPER, padx=18, pady=16)
        form.pack(fill="both", expand=True, padx=3, pady=(0, 3))
        form.columnconfigure(0, weight=1)
        options = tk.Frame(form, background=PAPER)
        options.grid(row=0, column=0, sticky="ew")
        options.columnconfigure((0, 1), weight=1, uniform="option")
        self.options = []
        for column, (value, label) in enumerate((("local", "本机"), ("remote", "输入地址"))):
            option = tk.Radiobutton(
                options, text=label, value=value, variable=self.mode, command=self.switch_mode,
                indicatoron=False, background="#fafafc", foreground=INK, selectcolor="#f7eddb",
                activebackground="#ffe8ae", activeforeground=INK, font=(FONT, 11, "bold"),
                highlightbackground=RULE, highlightcolor="#975500", highlightthickness=1,
                relief="flat", borderwidth=0, pady=9, cursor="hand2",
            )
            option.grid(row=0, column=column, sticky="ew", padx=(0, 5) if column == 0 else (5, 0))
            self.options.append(option)

        self.address_box = tk.Frame(form, background=PAPER)
        self.address_box.grid(row=1, column=0, sticky="ew", pady=(13, 0))
        tk.Label(self.address_box, text="聊天室地址", background=PAPER, foreground=INK, font=(FONT, 10, "bold")).pack(
            side="top", anchor="w",
        )
        self.entry = tk.Entry(
            self.address_box, textvariable=self.address, background="#fafafc", foreground=INK,
            font=(FONT, 11), borderwidth=1, relief="solid", highlightcolor="#975500",
            highlightbackground=RULE, highlightthickness=1,
        )
        self.entry.pack(fill="x", ipady=6, pady=(5, 0))

        self.feedback = tk.Label(
            form, background=PAPER, foreground=ERROR, font=(FONT, 9, "bold"),
            anchor="w", justify="left", wraplength=430,
        )
        self.feedback.grid(row=2, column=0, sticky="ew", pady=(7, 0))
        self.feedback.grid_remove()
        self.enter_button = tk.Button(
            form, text="进入", command=self.enter, font=(FONT, 11, "bold"),
            background=AMBER, foreground="#1d150a", activebackground="#ffc449",
            disabledforeground="#785c25", highlightbackground="#d9941a", highlightcolor="#975500",
            highlightthickness=1, relief="raised", borderwidth=1, padx=25, pady=6, cursor="hand2",
        )
        self.enter_button.grid(row=3, column=0, sticky="e", pady=(13, 0))
        self.switch_mode()
        self.options[0].focus_set()

    def switch_mode(self) -> None:
        remote = self.mode.get() == "remote"
        for selected, option in zip((not remote, remote), self.options):
            option.configure(highlightbackground="#975500" if selected else RULE)
        if remote:
            self.address_box.grid()
            self.entry.focus_set()
        else:
            self.address_box.grid_remove()
        self.show_feedback("")

    def show_feedback(self, message: str, *, error: bool = False) -> None:
        if message:
            self.feedback.configure(text=message, foreground=ERROR if error else "#53565b")
            self.feedback.grid()
        else:
            self.feedback.grid_remove()

    def enter(self) -> None:
        if self.enter_button.cget("state") == "disabled":
            return
        remote = self.mode.get() == "remote"
        address = self.address.get()
        result: SimpleQueue[str | LauncherError] = SimpleQueue()
        self.set_busy(True)
        self.show_feedback("正在检查聊天室地址…" if remote else "正在打开本机聊天室…")

        def load() -> None:
            try:
                result.put(remote_chatroom(address) if remote else self.local.open())
            except LauncherError as error:
                result.put(error)
            except Exception:
                LOG.exception("Could not open chatroom")
                result.put(LauncherError("打开聊天室失败，请重试。"))

        Thread(target=load, daemon=True).start()
        deadline = monotonic() + REMOTE_CHECK_DEADLINE if remote else None
        self.window.after(50, self.read_result, result, deadline)

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        for widget in (*self.options, self.entry, self.enter_button):
            widget.configure(state=state)

    def read_result(self, result: SimpleQueue[str | LauncherError], deadline: float | None) -> None:
        if self.closing:
            return
        try:
            answer = result.get_nowait()
        except Empty:
            if deadline is None or monotonic() < deadline:
                self.window.after(50, self.read_result, result, deadline)
                return
            answer = LauncherError("访问聊天室超时，请检查地址和服务状态。")

        self.set_busy(False)
        if isinstance(answer, LauncherError):
            self.show_feedback(str(answer), error=True)
            if self.mode.get() == "remote":
                self.entry.focus_set()
            return

        try:
            opened = webbrowser.open(answer)
        except (webbrowser.Error, OSError):
            opened = False
        if not opened:
            self.show_feedback("无法打开默认浏览器，请检查 Windows 的浏览器设置。", error=True)
        elif self.mode.get() == "local" and self.local.running:
            self.show_feedback("已打开聊天室。聊天时请保持启动器运行。")
        else:
            self.show_feedback("已在浏览器打开聊天室。")

    def close(self) -> None:
        self.closing = True
        self.local.stop()
        self.window.withdraw()
        self.finish_closing(monotonic() + 3)

    def finish_closing(self, deadline: float) -> None:
        if self.local.running and monotonic() < deadline:
            self.window.after(50, self.finish_closing, deadline)
        else:
            self.window.destroy()


def main() -> None:
    window = tk.Tk()
    LauncherWindow(window)
    window.mainloop()


if __name__ == "__main__":
    main()
