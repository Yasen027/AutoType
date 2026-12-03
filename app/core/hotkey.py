
from collections.abc import Callable
from pynput import keyboard


class HotkeyManager:

    def __init__(
        self,
        on_pause: Callable[[], None],
        on_stop: Callable[[], None]
    ) -> None:

        self.listener = keyboard.GlobalHotKeys({
            "<f8>": on_pause,
            "<f9>": on_stop
        })

    def start(self) -> None:
        self.listener.start()

    def stop(self) -> None:
        self.listener.stop()
