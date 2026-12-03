
import ctypes
from ctypes import wintypes


user32 = ctypes.WinDLL("user32", use_last_error=True)

get_window = user32.GetForegroundWindow
get_window.argtypes = []
get_window.restype = wintypes.HWND


def get_foreground_window() -> int:
    return int(get_window() or 0)


class WindowGuard:

    def __init__(self) -> None:
        self.target_window: int = 0

    def capture(self) -> bool:
        self.target_window = get_foreground_window()
        return self.target_window != 0

    def is_valid(self) -> bool:
        return (
            self.target_window != 0
            and get_foreground_window() == self.target_window
        )
