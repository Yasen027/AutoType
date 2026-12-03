
from threading import Event

from PySide6.QtCore import QThread, Signal

from app.core.engine import TypingEngine
from app.core.window_guard import WindowGuard


class TypingWorker(QThread):

    # 状态信号
    status = Signal(str)

    # 已输入字符数、总字符数
    progress = Signal(int, int)

    def __init__(
        self,
        text: str,
        interval: float,
        delay: int = 5,
        protect_window: bool = True,
        own_window: int = 0,
        *,
        match_indentation: bool = False,
        match_brackets: bool = False
    ) -> None:

        super().__init__()

        self.text = text
        self.interval = interval
        self.delay = delay

        self.protect_window = protect_window
        self.own_window = own_window
        self.match_indentation = match_indentation
        self.match_brackets = match_brackets

        self.engine = TypingEngine()
        self.typing_started = Event()

    def run(self) -> None:

        try:
            # 启动倒计时
            for i in range(self.delay, 0, -1):

                self.status.emit(f"倒计时：{i} 秒")

                if self.engine.stop_event.wait(1):
                    self.status.emit("已停止")
                    return

            # 记录目标窗口
            guard = WindowGuard()

            if not guard.capture():
                raise RuntimeError("无法获取目标窗口")

            # 防止输入到 AutoType 自身
            if guard.target_window == self.own_window:
                raise RuntimeError("请先切换到目标输入框")

            self.typing_started.set()

            self.status.emit("正在输入...")

            completed = self.engine.start(
                text=self.text,
                interval=self.interval,
                on_progress=self.report_progress,
                guard=guard if self.protect_window else None,
                match_indentation=self.match_indentation,
                match_brackets=self.match_brackets
            )

            if completed:
                self.status.emit("输入完成")
            else:
                self.status.emit("已停止")

        except Exception as e:

            self.status.emit(f"输入中止：{e}")

        finally:

            self.typing_started.clear()

    def report_progress(
        self,
        current: int,
        total: int
    ) -> None:

        self.progress.emit(current, total)

    def pause(self) -> None:
        self.engine.pause()

    def resume(self) -> None:
        self.engine.resume()

    def stop(self) -> None:
        self.engine.stop()
