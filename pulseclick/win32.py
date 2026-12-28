"""The few Windows API calls PulseClick needs, via ctypes."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from pulseclick.core import Settings

user32 = ctypes.WinDLL("user32", use_last_error=True)
winmm = ctypes.WinDLL("winmm")

INPUT_MOUSE = 0
_BUTTON_FLAGS = {
    "left": (0x0002, 0x0004),
    "right": (0x0008, 0x0010),
    "middle": (0x0020, 0x0040),
}


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUT(ctypes.Structure):
    # MOUSEINPUT is the largest member of the native union, so the size matches.
    _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.GetCursorPos.argtypes = (ctypes.POINTER(wintypes.POINT),)
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
user32.WindowFromPoint.argtypes = (wintypes.POINT,)
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = ctypes.c_short

# Keys that can be bound as the start/stop hotkey.
KEY_NAMES: dict[int, str] = {
    **{0x70 + i: f"F{i + 1}" for i in range(24)},
    **{code: chr(code) for code in range(ord("A"), ord("Z") + 1)},
    **{code: chr(code) for code in range(ord("0"), ord("9") + 1)},
    **{0x60 + i: f"Num {i}" for i in range(10)},
    0x13: "Pause",
    0x20: "Space",
    0x21: "Page Up",
    0x22: "Page Down",
    0x23: "End",
    0x24: "Home",
    0x2D: "Insert",
    0x2E: "Delete",
    0x91: "Scroll Lock",
    0xC0: "`",
}
VK_ESCAPE = 0x1B


def enable_dpi_awareness() -> None:
    """Keep the UI sharp and cursor coordinates exact on scaled displays."""
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except OSError:
        user32.SetProcessDPIAware()


def high_resolution_timer(enable: bool) -> None:
    (winmm.timeBeginPeriod if enable else winmm.timeEndPeriod)(1)


def key_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def cursor_position() -> tuple[int, int]:
    point = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def cursor_over_own_window() -> bool:
    point = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    hwnd = user32.WindowFromPoint(point)
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value == os.getpid()


def click(settings: Settings) -> bool:
    """Perform one (single or double) click. Returns False if skipped."""
    if settings.fixed_position:
        user32.SetCursorPos(settings.x, settings.y)
    # Never click PulseClick itself, or the Stop button would restart the run.
    if cursor_over_own_window():
        return False
    down, up = _BUTTON_FLAGS[settings.button]
    flags = [down, up] * (2 if settings.double else 1)
    events = (INPUT * len(flags))(
        *(INPUT(INPUT_MOUSE, MOUSEINPUT(dwFlags=flag)) for flag in flags)
    )
    if user32.SendInput(len(events), events, ctypes.sizeof(INPUT)) != len(events):
        raise ctypes.WinError(ctypes.get_last_error())
    return True
