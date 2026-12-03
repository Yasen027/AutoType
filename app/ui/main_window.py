
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QPushButton,
    QSpinBox,
    QProgressBar,
    QCheckBox,
    QFrame
)

from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import (
    QCloseEvent,
    QPaintEvent,
    QPixmap,
    QPainter,
    QPainterPath,
    QColor,
    QIcon
)

from app.core.worker import TypingWorker
from app.core.hotkey import HotkeyManager
from app.core.engine import normalize_text


# =========================
# 图片资源路径
# =========================

BASE_DIR = Path(__file__).resolve().parents[2]

ASSETS_DIR = BASE_DIR / "assets"

AVATAR_PATH = ASSETS_DIR / "avatar.png"
BACKGROUND_PATH = ASSETS_DIR / "background.jpg"
ICON_PATH = ASSETS_DIR / "icon.ico"


class MainWindow(QWidget):

    pause_requested = Signal()
    stop_requested = Signal()

    def __init__(self) -> None:

        super().__init__()

        self.setWindowTitle("AutoType v0.6")
        self.resize(620, 650)
        self.setMinimumSize(500, 600)

        self.worker: TypingWorker | None = None

        # 加载背景图片
        self.background = QPixmap(str(BACKGROUND_PATH))

        # 背景遮罩透明度
        self.overlay_alpha = 115

        # 设置窗口图标
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))

        elif AVATAR_PATH.exists():
            self.setWindowIcon(QIcon(str(AVATAR_PATH)))

        # 初始化界面
        self.init_ui()

        # 加载样式
        self.init_style()

        # 绑定事件
        self.init_events()

        # 初始化快捷键
        self.init_hotkeys()

    # =========================
    # 初始化界面
    # =========================

    def init_ui(self) -> None:

        layout = QVBoxLayout(self)

        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        # =====================
        # 顶部头像和标题
        # =====================

        header = QHBoxLayout()
        header.setSpacing(16)

        self.avatar = QLabel()
        self.avatar.setFixedSize(80, 80)

        self.load_avatar()

        self.title_label = QLabel("偷懒神器")
        self.title_label.setObjectName("title")

        self.subtitle_label = QLabel("自动键盘输入助手")
        self.subtitle_label.setObjectName("subtitle")

        title_layout = QVBoxLayout()
        title_layout.setSpacing(4)

        title_layout.addWidget(self.title_label)
        title_layout.addWidget(self.subtitle_label)

        self.version_label = QLabel("v0.6")
        self.version_label.setObjectName("version")

        header.addWidget(self.avatar)
        header.addLayout(title_layout)
        header.addStretch()
        header.addWidget(self.version_label)

        layout.addLayout(header)

        # =====================
        # 文本输入区域
        # =====================

        text_header = QHBoxLayout()

        self.label = QLabel("输入内容")
        self.label.setObjectName("sectionTitle")

        self.count_label = QLabel("共 0 个字符")
        self.count_label.setObjectName("secondary")

        text_header.addWidget(self.label)
        text_header.addStretch()
        text_header.addWidget(self.count_label)

        self.text_edit = QTextEdit()

        self.text_edit.setPlaceholderText(
            "请输入需要自动输入的内容...\n"
            "支持中文、英文、数字和 Emoji"
        )

        self.text_edit.setMinimumHeight(160)

        layout.addLayout(text_header)
        layout.addWidget(self.text_edit, 1)

        # =====================
        # 参数设置
        # =====================

        settings_layout = QHBoxLayout()
        settings_layout.setSpacing(12)

        # 输入间隔卡片
        interval_card = QFrame()
        interval_card.setObjectName("panel")

        interval_layout = QVBoxLayout(interval_card)

        self.interval_label = QLabel("输入间隔")
        self.interval_label.setObjectName("secondary")

        self.interval = QSpinBox()
        self.interval.setRange(10, 5000)
        self.interval.setValue(100)
        self.interval.setSuffix(" ms")

        interval_layout.addWidget(self.interval_label)
        interval_layout.addWidget(self.interval)

        # 倒计时卡片
        delay_card = QFrame()
        delay_card.setObjectName("panel")

        delay_layout = QVBoxLayout(delay_card)

        self.delay_label = QLabel("启动倒计时")
        self.delay_label.setObjectName("secondary")

        self.delay = QSpinBox()
        self.delay.setRange(1, 60)
        self.delay.setValue(5)
        self.delay.setSuffix(" 秒")

        delay_layout.addWidget(self.delay_label)
        delay_layout.addWidget(self.delay)

        settings_layout.addWidget(interval_card)
        settings_layout.addWidget(delay_card)

        layout.addLayout(settings_layout)

        # =====================
        # 窗口保护
        # =====================

        self.protect_window = QCheckBox(
            "启用目标窗口焦点保护"
        )

        self.protect_window.setChecked(True)

        layout.addWidget(self.protect_window)

        self.match_indentation = QCheckBox("兼容编辑器自动缩进")
        self.match_indentation.setToolTip("用原文的行首缩进覆盖编辑器在换行后自动添加的缩进。")
        layout.addWidget(self.match_indentation)

        self.match_brackets = QCheckBox("兼容括号自动补全（从文末输入）")
        self.match_brackets.setToolTip(
            "用 Ctrl+End 跳到文末后逐字输入。键入 {、( 或 （ 后清理编辑器补出的右括号。"
        )
        layout.addWidget(self.match_brackets)

        # =====================
        # 进度卡片
        # =====================

        progress_card = QFrame()
        progress_card.setObjectName("panel")

        progress_layout = QVBoxLayout(progress_card)
        progress_layout.setSpacing(12)

        progress_title = QLabel("输入进度")
        progress_title.setObjectName("sectionTitle")

        self.progress_bar = QProgressBar()

        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setFixedHeight(20)

        # 进度统计
        stats_layout = QHBoxLayout()

        self.sent_label = QLabel("已输入：0")
        self.remaining_label = QLabel("剩余：0")
        self.eta_label = QLabel("预计剩余：0.0s")

        stats_layout.addWidget(self.sent_label)
        stats_layout.addStretch()

        stats_layout.addWidget(self.remaining_label)
        stats_layout.addStretch()

        stats_layout.addWidget(self.eta_label)

        progress_layout.addWidget(progress_title)
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addLayout(stats_layout)

        layout.addWidget(progress_card)

        # =====================
        # 开始按钮
        # =====================

        self.start_button = QPushButton("开始输入")
        self.start_button.setObjectName("startButton")
        self.start_button.setMinimumHeight(46)

        layout.addWidget(self.start_button)

        # =====================
        # 其他功能按钮
        # =====================

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.pause_button = QPushButton("暂停输入")

        self.stop_button = QPushButton("停止输入")
        self.stop_button.setObjectName("stopButton")

        self.clear_button = QPushButton("清空文本")

        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)

        button_layout.addWidget(self.pause_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.clear_button)

        layout.addLayout(button_layout)

        # =====================
        # 底部状态栏
        # =====================

        footer = QHBoxLayout()

        self.status = QLabel("当前状态：就绪")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)

        self.hotkey_label = QLabel(
            "F8 暂停/继续 · F9 停止"
        )

        self.hotkey_label.setObjectName("secondary")

        footer.addWidget(self.status, 1)
        footer.addWidget(self.hotkey_label)

        layout.addLayout(footer)

    # =========================
    # 加载圆形头像
    # =========================

    def load_avatar(self) -> None:

        pixmap = QPixmap(str(AVATAR_PATH))

        if pixmap.isNull():

            self.avatar.setText("AT")
            self.avatar.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            self.avatar.setObjectName("avatarFallback")

            return

        size = 80

        # 等比例缩放，填满头像区域
        scaled = pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation
        )

        # 创建透明画布
        result = QPixmap(size, size)

        result.fill(Qt.GlobalColor.transparent)

        painter = QPainter(result)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        # 创建圆形裁剪区域
        path = QPainterPath()

        path.addEllipse(0, 0, size, size)

        painter.setClipPath(path)

        # 图片居中
        x = (size - scaled.width()) // 2
        y = (size - scaled.height()) // 2

        painter.drawPixmap(x, y, scaled)

        painter.end()

        self.avatar.setPixmap(result)

    # =========================
    # 绘制窗口背景
    # =========================

    def paintEvent(self, event: QPaintEvent) -> None:

        painter = QPainter(self)

        # 默认背景颜色
        painter.fillRect(
            self.rect(),
            QColor("#181825")
        )

        if not self.background.isNull():

            # 等比例缩放背景图片
            scaled = self.background.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )

            # 背景居中
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2

            painter.drawPixmap(x, y, scaled)

            # 深色遮罩，提高文字可读性
            painter.fillRect(
                self.rect(),
                QColor(0, 0, 0, self.overlay_alpha)
            )

        painter.end()

    # =========================
    # QSS 界面样式
    # =========================

    def init_style(self) -> None:

        self.setStyleSheet("""

            QWidget {
                color: #f4f4f5;
                font-family: "Microsoft YaHei UI";
                font-size: 13px;
            }

            QLabel {
                background: transparent;
            }

            QLabel#title {
                font-size: 30px;
                font-weight: bold;
                color: #ffffff;
            }

            QLabel#subtitle {
                font-size: 13px;
                color: #ddd6fe;
            }

            QLabel#version {
                color: #ddd6fe;
                font-size: 12px;
            }

            QLabel#sectionTitle {
                font-size: 14px;
                font-weight: bold;
            }

            QLabel#secondary {
                color: #d4d4e0;
                font-size: 12px;
            }

            QLabel#status {
                color: #c4b5fd;
                font-size: 12px;
            }

            QLabel#avatarFallback {
                background-color: #8b5cf6;
                border-radius: 40px;
                color: white;
                font-size: 26px;
                font-weight: bold;
            }

            QFrame#panel {
                background-color: rgba(20, 22, 36, 190);
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 12px;
            }

            QTextEdit {
                background-color: rgba(20, 22, 36, 185);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 50);
                border-radius: 12px;
                padding: 12px;
                font-size: 15px;
                selection-background-color: #8b5cf6;
            }

            QTextEdit:focus {
                border: 1px solid #c4b5fd;
            }

            QSpinBox {
                background-color: rgba(255, 255, 255, 18);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 8px;
                padding: 8px;
                font-size: 18px;
                font-weight: bold;
            }

            QSpinBox:focus {
                border: 1px solid #a78bfa;
            }

            QSpinBox:disabled {
                color: #a1a1aa;
            }

            QPushButton {
                background-color: rgba(255, 255, 255, 30);
                color: #ffffff;
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 9px;
                padding: 10px;
                font-size: 13px;
            }

            QPushButton:hover {
                background-color: rgba(255, 255, 255, 55);
                border: 1px solid #c4b5fd;
            }

            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 15);
            }

            QPushButton#startButton {
                background-color: #8b5cf6;
                border: none;
                font-size: 15px;
                font-weight: bold;
            }

            QPushButton#startButton:hover {
                background-color: #a78bfa;
            }

            QPushButton#startButton:pressed {
                background-color: #7c3aed;
            }

            QPushButton#stopButton {
                background-color: rgba(220, 38, 38, 150);
                border: none;
            }

            QPushButton#stopButton:hover {
                background-color: #ef4444;
            }

            QPushButton:disabled,
            QPushButton#startButton:disabled,
            QPushButton#stopButton:disabled {
                background-color: rgba(100, 100, 120, 90);
                color: #a1a1aa;
                border: none;
            }

            QCheckBox {
                color: #e4e4e7;
                spacing: 8px;
            }

            QProgressBar {
                background-color: rgba(255, 255, 255, 25);
                color: #ffffff;
                border: none;
                border-radius: 10px;
                text-align: center;
                font-weight: bold;
            }

            QProgressBar::chunk {
                background-color: #a78bfa;
                border-radius: 10px;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 0px;
            }

            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 70);
                border-radius: 4px;
                min-height: 20px;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

        """)

    # =========================
    # 绑定事件
    # =========================

    def init_events(self) -> None:

        self.text_edit.textChanged.connect(
            self.update_count
        )

        self.interval.valueChanged.connect(
            self.update_count
        )

        self.start_button.clicked.connect(
            self.start_typing
        )

        self.pause_button.clicked.connect(
            self.toggle_pause
        )

        self.stop_button.clicked.connect(
            self.stop_typing
        )

        self.clear_button.clicked.connect(
            self.text_edit.clear
        )

    # =========================
    # 全局快捷键
    # =========================

    def init_hotkeys(self) -> None:

        self.pause_requested.connect(
            self.toggle_pause,
            Qt.ConnectionType.QueuedConnection
        )

        self.stop_requested.connect(
            self.stop_typing,
            Qt.ConnectionType.QueuedConnection
        )

        self.hotkey = HotkeyManager(
            on_pause=self.pause_requested.emit,
            on_stop=self.stop_requested.emit
        )

        self.hotkey.start()

    # =========================
    # 更新字符统计
    # =========================

    def update_count(self) -> None:

        text = normalize_text(
            self.text_edit.toPlainText()
        )

        total = len(text)

        self.count_label.setText(
            f"共 {total} 个字符"
        )

        if self.worker is None:
            self.update_progress(0, total)

    # =========================
    # 更新进度
    # =========================

    def update_progress(
        self,
        current: int,
        total: int
    ) -> None:

        percent = int(current / total * 100) if total else 0

        remaining = max(0, total - current)

        interval = self.interval.value() / 1000

        eta = remaining * interval

        self.progress_bar.setValue(percent)

        self.sent_label.setText(
            f"已输入：{current}"
        )

        self.remaining_label.setText(
            f"剩余：{remaining}"
        )

        self.eta_label.setText(
            f"预计剩余：{eta:.1f}s"
        )

    # =========================
    # 开始输入
    # =========================

    def start_typing(self) -> None:

        text = normalize_text(
            self.text_edit.toPlainText()
        )

        if not text:
            self.status.setText("请输入文本")
            return

        if self.worker is not None:
            return

        interval = self.interval.value() / 1000
        delay = self.delay.value()

        self.update_progress(0, len(text))

        self.start_button.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.clear_button.setEnabled(False)

        self.text_edit.setReadOnly(True)
        self.interval.setEnabled(False)
        self.delay.setEnabled(False)
        self.protect_window.setEnabled(False)
        self.match_indentation.setEnabled(False)
        self.match_brackets.setEnabled(False)

        self.worker = TypingWorker(
            text=text,
            interval=interval,
            delay=delay,
            protect_window=self.protect_window.isChecked(),
            own_window=int(self.winId()),
            match_indentation=self.match_indentation.isChecked(),
            match_brackets=self.match_brackets.isChecked()
        )

        self.worker.status.connect(
            self.status.setText
        )

        self.worker.progress.connect(
            self.update_progress
        )

        self.worker.finished.connect(
            self.typing_finished
        )

        self.worker.start()

    # =========================
    # 暂停与继续
    # =========================

    def toggle_pause(self) -> None:

        if self.worker is None:
            return

        if not self.worker.isRunning():
            return

        if not self.worker.typing_started.is_set():
            return

        if self.worker.engine.stop_event.is_set():
            return

        if self.worker.engine.is_paused():

            self.worker.resume()

            self.pause_button.setText("暂停输入")
            self.status.setText("正在输入...")

        else:

            self.worker.pause()

            self.pause_button.setText("继续输入")
            self.status.setText("已暂停")

    # =========================
    # 停止输入
    # =========================

    def stop_typing(self) -> None:

        if self.worker is None:
            return

        if self.worker.isRunning():

            self.worker.stop()

            self.pause_button.setEnabled(False)
            self.stop_button.setEnabled(False)

            self.status.setText("正在停止...")

    # =========================
    # 输入结束
    # =========================

    def typing_finished(self) -> None:

        self.start_button.setEnabled(True)
        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.clear_button.setEnabled(True)

        self.pause_button.setText("暂停输入")

        self.text_edit.setReadOnly(False)

        self.interval.setEnabled(True)
        self.delay.setEnabled(True)
        self.protect_window.setEnabled(True)
        self.match_indentation.setEnabled(True)
        self.match_brackets.setEnabled(True)

        if self.worker is not None:

            self.worker.deleteLater()
            self.worker = None

    # =========================
    # 关闭窗口
    # =========================

    def closeEvent(self, event: QCloseEvent) -> None:

        if self.worker is not None:

            if self.worker.isRunning():

                self.stop_typing()

                event.ignore()

                return

        self.hotkey.stop()

        event.accept()
