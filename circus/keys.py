"""Keys: names for keys, hotkey text like "Ctrl+Alt+N", which program is in front, and the key listener
the counters use.

The listener only listens. It never sends input to a game and never reads a game's memory or network.
It sees key presses the way OBS input overlays do, passes every key on untouched, and hands the app
only the keys a counter asks for. Nothing else is stored or recorded.
"""
from __future__ import annotations

import sys
import threading

# --------------------------------------------------------------------------- key names
_NAMES = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt", 0x13: "Pause",
    0x14: "CapsLock", 0x1B: "Esc", 0x20: "Space", 0x21: "PageUp", 0x22: "PageDown", 0x23: "End", 0x24: "Home",
    0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down", 0x2D: "Insert", 0x2E: "Delete",
    0x60: "Num0", 0x61: "Num1", 0x62: "Num2", 0x63: "Num3", 0x64: "Num4", 0x65: "Num5", 0x66: "Num6", 0x67: "Num7",
    0x68: "Num8", 0x69: "Num9", 0x6A: "Num*", 0x6B: "Num+", 0x6D: "Num-", 0x6E: "Num.", 0x6F: "Num/",
    0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".", 0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
    # mouse buttons, for games where the counted thing is a click (side buttons mostly)
    0x01: "Mouse1", 0x02: "Mouse2", 0x04: "Mouse3", 0x05: "Mouse4", 0x06: "Mouse5",
}
for _i in range(10):
    _NAMES[0x30 + _i] = str(_i)
for _i in range(26):
    _NAMES[0x41 + _i] = chr(0x41 + _i)
for _i in range(1, 25):
    _NAMES[0x6F + _i] = f"F{_i}"
_BY_NAME = {v.lower(): k for k, v in _NAMES.items()}
_BY_NAME.update({"spacebar": 0x20, "return": 0x0D, "escape": 0x1B, "control": 0x11, "plus": 0xBB, "minus": 0xBD})
# left/right versions of the modifiers, as the listener reports them, mapped to the plain ones
_SIDE = {0xA0: 0x10, 0xA1: 0x10, 0xA2: 0x11, 0xA3: 0x11, 0xA4: 0x12, 0xA5: 0x12}
MODIFIERS = {0x10, 0x11, 0x12, 0x5B, 0x5C}


def key_name(vk: int) -> str:
    return _NAMES.get(_SIDE.get(vk, vk), f"Key {vk}")


def key_code(name: str) -> int | None:
    return _BY_NAME.get((name or "").strip().lower())


MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
_MODS = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "win": MOD_WIN}


def parse_hotkey(text: str) -> tuple[int, int] | None:
    """'Ctrl+Alt+N' -> (modifiers, vk). A hotkey needs at least one of Ctrl/Alt/Win so it can't
    swallow a key the game needs. None if it isn't a usable hotkey."""
    parts = [p.strip() for p in (text or "").replace(" ", "").split("+") if p.strip()]
    if not parts:
        return None
    mods = 0
    for p in parts[:-1]:
        m = _MODS.get(p.lower())
        if not m:
            return None
        mods |= m
    vk = key_code(parts[-1])
    if vk is None or vk in MODIFIERS or vk < 0x08 or not mods & (MOD_CONTROL | MOD_ALT | MOD_WIN):
        return None
    return mods, vk


def format_hotkey(text: str) -> str:
    """Tidy spelling: 'ctrl + alt+n' -> 'Ctrl+Alt+N'. Empty string if it isn't usable."""
    p = parse_hotkey(text)
    if not p:
        return ""
    mods, vk = p
    names = [n for m, n in ((MOD_CONTROL, "Ctrl"), (MOD_ALT, "Alt"), (MOD_SHIFT, "Shift"), (MOD_WIN, "Win")) if mods & m]
    return "+".join(names + [key_name(vk)])


# --------------------------------------------------------------------------- the program in front
def foreground_exe() -> str:
    """The exe name (lower case) of the window in front, or '' if unknown."""
    if sys.platform != "win32":
        return ""
    try:
        import ctypes
        from ctypes import wintypes
        import psutil
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return psutil.Process(pid.value).name().lower() if pid.value else ""
    except Exception:
        return ""


# --------------------------------------------------------------------------- the listener
class KeyListener:
    """A low-level keyboard + mouse-button hook on its own thread. on_key(vk, down) is called for
    every key, only to compare against the counters' keys; the hook always passes the key on."""

    def __init__(self, on_key):
        self.on_key = on_key
        self.running = False
        self._thread_id = 0

    def start(self) -> bool:
        if sys.platform != "win32" or self.running:
            return False
        self.running = True
        threading.Thread(target=self._loop, daemon=True, name="key-listener").start()
        return True

    def stop(self) -> None:
        if self._thread_id:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)   # WM_QUIT
        self.running = False

    def _loop(self) -> None:
        import ctypes
        from ctypes import wintypes
        user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self._thread_id = kernel32.GetCurrentThreadId()
        LRESULT = ctypes.c_ssize_t
        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.CallNextHookEx.argtypes = (wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.CallNextHookEx.restype = LRESULT
        user32.SetWindowsHookExW.argtypes = (ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD)
        user32.SetWindowsHookExW.restype = wintypes.HHOOK

        class KBD(ctypes.Structure):
            _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

        class MSLL(ctypes.Structure):
            _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD), ("flags", wintypes.DWORD),
                        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

        WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
        MOUSE = {0x201: (0x01, True), 0x202: (0x01, False), 0x204: (0x02, True), 0x205: (0x02, False),
                 0x207: (0x04, True), 0x208: (0x04, False)}

        def emit(vk, down):
            try:
                self.on_key(_SIDE.get(vk, vk), down)
            except Exception:
                pass                        # a counter problem must never block the keyboard

        @HOOKPROC
        def kb(n, wparam, lparam):
            if n == 0 and wparam in (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP):
                k = ctypes.cast(lparam, ctypes.POINTER(KBD)).contents
                emit(k.vkCode, wparam in (WM_KEYDOWN, WM_SYSKEYDOWN))
            return user32.CallNextHookEx(None, n, wparam, lparam)

        @HOOKPROC
        def ms(n, wparam, lparam):
            if n == 0:
                if wparam in MOUSE:
                    emit(*MOUSE[wparam])
                elif wparam in (0x20B, 0x20C):              # side buttons (XBUTTON1/2)
                    m = ctypes.cast(lparam, ctypes.POINTER(MSLL)).contents
                    emit(0x05 if (m.mouseData >> 16) == 1 else 0x06, wparam == 0x20B)
            return user32.CallNextHookEx(None, n, wparam, lparam)

        self._procs = (kb, ms)                              # keep them alive
        h1 = user32.SetWindowsHookExW(13, kb, None, 0)      # WH_KEYBOARD_LL
        h2 = user32.SetWindowsHookExW(14, ms, None, 0)      # WH_MOUSE_LL
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        for h in (h1, h2):
            if h:
                user32.UnhookWindowsHookEx(h)
        self.running = False
