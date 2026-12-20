"""Global hotkeys that work while a game has focus. Windows only, no extra packages.

Every hotkey is text in Settings ("Ctrl+Alt+N"), so one a game already uses can be changed.
reload() re-registers them all after a change.
"""
from __future__ import annotations

import sys
import threading

from .keys import MOD_NOREPEAT, parse_hotkey

WM_HOTKEY, WM_APP_RELOAD = 0x0312, 0x8001


class Hotkeys:
    def __init__(self, get_bindings):
        """get_bindings() -> {hotkey text: function}. Called again on every reload()."""
        self.get_bindings = get_bindings
        self.failed: list[str] = []       # hotkeys another program already uses
        self._thread_id = 0

    def start(self) -> None:
        if sys.platform == "win32":
            threading.Thread(target=self._loop, daemon=True, name="hotkeys").start()

    def reload(self) -> None:
        if self._thread_id:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_APP_RELOAD, 0, 0)

    def _loop(self) -> None:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        actions: dict[int, object] = {}

        def register():
            for i in list(actions):
                user32.UnregisterHotKey(None, i)
            actions.clear()
            failed = []
            for i, (text, fn) in enumerate(self.get_bindings().items(), start=1):
                p = parse_hotkey(text)
                if not p:
                    continue
                if user32.RegisterHotKey(None, i, p[0] | MOD_NOREPEAT, p[1]):
                    actions[i] = fn
                else:
                    failed.append(text)
            self.failed = failed

        register()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_APP_RELOAD:
                register()
            elif msg.message == WM_HOTKEY and msg.wParam in actions:
                fn = actions[msg.wParam]
                threading.Thread(target=_run, args=(fn,), daemon=True).start()


def _run(fn) -> None:
    try:
        fn()
    except Exception as e:               # a failing action must not kill the hotkeys
        print("hotkey action failed:", e)
