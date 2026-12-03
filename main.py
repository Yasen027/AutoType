
import sys
import ctypes
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

from app.ui.main_window import MainWindow


BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"


def main() -> None:

    # 设置 Windows 独立应用标识
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "AutoType.Desktop"
    )

    app = QApplication(sys.argv)

    # 设置任务栏及窗口图标
    icon_path = ASSETS_DIR / "icon.ico"

    if not icon_path.exists():
        icon_path = ASSETS_DIR / "avatar.png"

    icon = QIcon(str(icon_path))

    app.setWindowIcon(icon)

    window = MainWindow()
    window.setWindowIcon(icon)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
