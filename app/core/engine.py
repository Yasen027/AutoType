
from threading import Event
from collections.abc import Callable

import pyautogui

from app.core.unicode_input import type_unicode
from app.core.window_guard import WindowGuard


def normalize_text(text: str) -> str:
    return (
        text.replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\t", "    ")
    )


class TypingEngine:

    def __init__(self) -> None:

        self.stop_event = Event()

        self.resume_event = Event()
        self.resume_event.set()

        self.sent_count: int = 0
        self.total_count: int = 0

    def start(
        self,
        text: str,
        interval: float = 0.1,
        on_progress: Callable[[int, int], None] | None = None,
        guard: WindowGuard | None = None
    ) -> bool:

        text = normalize_text(text)

        self.sent_count = 0
        self.total_count = len(text)

        for char in text:

            # 检查停止状态
            if self.stop_event.is_set():
                return False

            # 检查暂停状态
            while not self.resume_event.wait(0.05):

                if self.stop_event.is_set():
                    return False

            if self.stop_event.is_set():
                return False

            # 鼠标紧急停止保护
            pyautogui.failSafeCheck()

            # 检查目标窗口是否改变
            if guard is not None:
                if not guard.is_valid():
                    raise RuntimeError(
                        "目标窗口发生变化，已停止输入"
                    )

            # 输入字符
            if char == "\n":
                pyautogui.press("enter")
            else:
                type_unicode(char)

            # 更新已发送字符数量
            self.sent_count += 1

            # 通知外部更新进度
            if on_progress is not None:
                on_progress(
                    self.sent_count,
                    self.total_count
                )

            # 最后一个字符发送后直接结束
            if self.sent_count == self.total_count:
                break

            if self.stop_event.wait(interval):
                return False

        return True

    def pause(self) -> None:
        self.resume_event.clear()

    def resume(self) -> None:
        self.resume_event.set()

    def stop(self) -> None:
        self.stop_event.set()
        self.resume_event.set()

    def is_paused(self) -> bool:
        return not self.resume_event.is_set()
