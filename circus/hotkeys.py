"""Global hotkeys (Ctrl+Alt+1..4) that work while a game has focus. Windows only, no extra packages."""
from __future__ import annotations

import sys
import threading

MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
WM_HOTKEY = 0x0312
KEYS = {"spotify": 0x31, "obs": 0x32, "twitch": 0x33, "chat": 0x34}   # the 1..4 keys
LABEL = {"spotify": "Ctrl+Alt+1", "obs": "Ctrl+Alt+2", "twitch": "Ctrl+Alt+3", "chat": "Ctrl+Alt+4"}


class Hotkeys:
    def __init__(self, actions: dict):
        self.actions = actions            # name -> function
        self.failed: list[str] = []       # names another program already uses

    def start(self) -> None:
        if sys.platform == "win32":
            threading.Thread(target=self._loop, daemon=True, name="hotkeys").start()

    def _loop(self) -> None:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        ids = {}
        for i, (name, vk) in enumerate(KEYS.items(), start=1):
            if name in self.actions and user32.RegisterHotKey(None, i, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, vk):
                ids[i] = name
            elif name in self.actions:
                self.failed.append(name)
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY and msg.wParam in ids:
                try:
                    self.actions[ids[msg.wParam]]()
                except Exception as e:      # a failing action must not kill the hotkeys
                    print("hotkey action failed:", e)
