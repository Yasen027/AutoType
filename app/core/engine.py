
from threading import Event
from collections.abc import Callable
from typing import Protocol, cast

import pyautogui

from app.core.unicode_input import type_unicode
from app.core.window_guard import WindowGuard


def normalize_text(text: str) -> str:
    return (
        text.replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\t", "    ")
    )


class _Hotkey(Protocol):
    def __call__(self, *keys: str, _pause: bool) -> None: ...


def _hotkey_without_pause(*keys: str) -> None:
    # The PyAutoGUI runtime supports this argument, but its hotkey stub omits it.
    hotkey = cast(_Hotkey, pyautogui.hotkey)
    hotkey(*keys, _pause=False)


def check_target(guard: WindowGuard | None) -> None:
    pyautogui.failSafeCheck()
    if guard is not None and not guard.is_valid():
        raise RuntimeError("目标窗口发生变化，已停止输入")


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
        guard: WindowGuard | None = None,
        *,
        match_indentation: bool = False,
        match_brackets: bool = False
    ) -> bool:

        text = normalize_text(text)

        self.sent_count = 0
        self.total_count = len(text)

        for index, char in enumerate(text):

            # 检查停止状态
            if self.stop_event.is_set():
                return False

            # 检查暂停状态
            while not self.resume_event.wait(0.05):

                if self.stop_event.is_set():
                    return False

            if self.stop_event.is_set():
                return False

            check_target(guard)

            if match_brackets and index == 0:
                # 将后续输入和删除限制在原有内容之后。
                _hotkey_without_pause("ctrl", "end")

            # 新行的第一个原文字符替换编辑器自动补出的缩进。
            if match_indentation and index > 0 and text[index - 1] == "\n":
                _hotkey_without_pause("shift", "home")

            if char == "\n":
                pyautogui.press("enter")
                if match_indentation and index + 1 == self.total_count:
                    if self.stop_event.is_set():
                        return False
                    check_target(guard)
                    _hotkey_without_pause("shift", "home")
                    # 先写临时字符，避免空选区上退格时删掉换行。
                    type_unicode("x")
                    pyautogui.press("backspace", _pause=False)
            else:
                type_unicode(char)
                if match_brackets and char in "{(（" and not self.stop_event.is_set():
                    check_target(guard)
                    pyautogui.press("delete", _pause=False)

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
