# AutoType

AutoType 是一款 Windows 自动键盘输入工具。它会在倒计时结束后，把文本逐字输入到当前获得焦点的输入框，支持中文、英文、数字、Emoji 和多行文本。

> **本项目仅供学习与技术交流。** 请在自己有权操作的环境中使用，并遵守目标应用的使用规则。

## 快速开始

已有打包好的 `AutoType.exe` 时，直接双击运行即可。也可以按下方步骤从源码启动或自行打包。

1. 打开记事本等目标应用，在 AutoType 的「输入内容」中填入需要发送的文本。
2. 设置「输入间隔」和「启动倒计时」。输入间隔默认 **100 毫秒**，可调范围为 10–5000 毫秒。倒计时默认 **5 秒**，可调范围为 1–60 秒。
3. 点击「开始输入」，在倒计时结束前切换到目标应用，并点击要接收文本的输入框。
4. AutoType 会显示已输入字符数、剩余字符数和预计剩余时间。

目标窗口焦点保护默认开启。倒计时结束时，AutoType 记录当前前台窗口，之后每次发送字符前都会检查前台窗口是否仍与记录一致。换行会发送一次 Enter，因此首次使用时可以在记事本里用一小段文本试一下。

如果目标代码编辑器会在按下 Enter 后自动补缩进，勾选「兼容编辑器自动缩进」再开始输入。AutoType 会用原文的行首缩进覆盖自动补出的缩进。

如果代码编辑器会自动补全 `{}`、`()` 或 `（）`，可以勾选「兼容括号自动补全（从文末输入）」。该模式适用于支持 Ctrl+End 跳到文末的编辑器。AutoType 会从文末逐字输入，并清理刚键入的左括号后面自动补出的右括号。需要修正编辑器的自动缩进时，可以同时勾选缩进兼容选项。

### 全局快捷键

| 按键 | 操作 |
| --- | --- |
| `F8` | 在输入开始后暂停或继续 |
| `F9` | 取消倒计时或停止当前输入 |

## 从源码运行

项目面向 Windows。本项目使用 Python 3.13 验证。在项目根目录打开 PowerShell，执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pynput==1.8.2
.\.venv\Scripts\python.exe main.py
```

界面基于 PySide6，全局快捷键依赖 `pynput`。`pynput` 单独列在安装命令中，因为当前的 `requirements.txt` 还未收录这项依赖。

## 打包为 EXE

安装运行依赖后，在项目根目录使用仓库里的 `AutoType.spec` 打包。

```powershell
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm AutoType.spec
```

打包完成后，程序位于 `dist\AutoType.exe`。`AutoType.spec` 会一起打包 `assets` 目录。更换程序图标时，请将新图片导出为标准 Windows ICO 文件，再替换 `assets\icon.ico`。

## 项目结构

```text
AutoType/
├── main.py                   # 应用入口
├── AutoType.spec             # PyInstaller 打包配置
├── requirements.txt         # Python 依赖
├── assets/                   # 头像、背景和程序图标
└── app/
    ├── core/
    │   ├── engine.py         # 逐字输入、暂停和停止
    │   ├── worker.py         # 后台线程、倒计时和进度
    │   ├── hotkey.py         # 全局快捷键
    │   ├── unicode_input.py  # Windows Unicode 键盘输入
    │   └── window_guard.py   # 目标窗口焦点检查
    └── ui/
        └── main_window.py    # 主窗口与交互
```
