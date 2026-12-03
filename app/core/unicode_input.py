
import ctypes
from ctypes import wintypes


# Windows API 常量
INPUT_KEYBOARD = 1

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

ULONG_PTR = ctypes.c_size_t


# 键盘输入结构体
class KEYBDINPUT(ctypes.Structure):

    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR)
    ]


# 鼠标输入结构体
class MOUSEINPUT(ctypes.Structure):

    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR)
    ]


# 硬件输入结构体
class HARDWAREINPUT(ctypes.Structure):

    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD)
    ]


# 输入事件联合体
class INPUT_UNION(ctypes.Union):

    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT)
    ]


# Windows INPUT 结构体
class INPUT(ctypes.Structure):

    _fields_ = [
        ("type", wintypes.DWORD),
        ("data", INPUT_UNION)
    ]


# 加载 Windows API
user32 = ctypes.WinDLL(
    "user32",
    use_last_error=True
)

send_input = user32.SendInput

send_input.argtypes = [
    wintypes.UINT,
    ctypes.POINTER(INPUT),
    ctypes.c_int
]

send_input.restype = wintypes.UINT


def type_unicode(char: str) -> None:

    # 转换成 UTF-16 编码
    encoded = char.encode("utf-16-le")

    events: list[INPUT] = []

    for i in range(0, len(encoded), 2):

        code = int.from_bytes(
            encoded[i:i + 2],
            "little"
        )

        # 按下字符
        key_down = INPUT()
        key_down.type = INPUT_KEYBOARD

        key_down.data.ki = KEYBDINPUT(
            0,
            code,
            KEYEVENTF_UNICODE,
            0,
            0
        )

        # 释放字符
        key_up = INPUT()
        key_up.type = INPUT_KEYBOARD

        key_up.data.ki = KEYBDINPUT(
            0,
            code,
            KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
            0,
            0
        )

        events.extend([key_down, key_up])

    if not events:
        return

    # 将事件转换成数组
    input_array = (INPUT * len(events))(*events)

    # 调用 Windows API
    sent = send_input(
        len(events),
        input_array,
        ctypes.sizeof(INPUT)
    )

    # 检查发送结果
    if sent != len(events):
        error = ctypes.get_last_error()

        raise OSError(
            f"SendInput 失败："
            f"发送 {sent}/{len(events)} 个事件，"
            f"错误码 {error}"
        )
