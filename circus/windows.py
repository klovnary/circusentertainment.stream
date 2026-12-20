"""The app's windows (pywebview): the launcher, the quick bar, the Settings window and the pop-out
Twitch chat. The launcher and quick bar are frameless and draw their own title bar in the chosen theme.
If pywebview can't start, everything opens in your browser instead."""
from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

from . import twitch

ICON = Path(__file__).parent / "assets" / "icon.ico"


class _DragApi:
    """Given to the frameless windows as their js_api. The page calls start_drag() on mouse-down in the
    title bar, and Windows itself moves the window (the same as a normal title bar): smooth, and the
    cursor stays on the spot you grabbed. (pywebview's own drag moves the window from JavaScript mouse
    events, which lags and drifts, worst with display scaling.)"""

    def __init__(self):
        self._w = None          # underscore: pywebview doesn't expose it to the page

    def start_drag(self) -> bool:
        try:
            return native_drag(self._w)
        except Exception as e:      # the page then falls back to moving the window itself
            print("native drag unavailable:", e)
            return False

    def move(self, x, y) -> None:
        """Fallback drag: move to a screen position."""
        if self._w:
            self._w.move(int(x), int(y))


def native_drag(w) -> bool:
    if sys.platform != "win32" or w is None or getattr(w, "native", None) is None:
        return False
    import ctypes
    from System import Action      # pythonnet, which pywebview's Windows backend runs on
    form = w.native
    user32 = ctypes.windll.user32
    user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    WM_NCLBUTTONDOWN, HTCAPTION = 0x00A1, 2

    def go():
        user32.ReleaseCapture()                                   # the web view holds the mouse: let go
        user32.SendMessageW(ctypes.c_void_p(int(form.Handle.ToInt64())), WM_NCLBUTTONDOWN, HTCAPTION, 0)

    form.BeginInvoke(Action(go))       # must run on the window's own thread
    return True


class Windows:
    def __init__(self, ctx, base_url: str):
        self.ctx, self.base = ctx, base_url
        self.launcher = self.bar = self.settings_win = self.chat = self.np = None
        self.counters_win = self.add_win = None
        self.quitting = False
        self.launcher_hidden = False
        try:
            import webview
            self.webview = webview
        except Exception:
            self.webview = None

    # ------------------------------------------------------------ helpers
    def _remember(self, w, key: str) -> None:
        geo = self.ctx.settings[key]

        def moved(x, y):
            geo["x"], geo["y"] = x, y
            self.ctx.settings.save()

        w.events.moved += moved
        if "width" in geo:
            def resized(width, height):
                geo["width"], geo["height"] = width, height
                self.ctx.settings.save()
            w.events.resized += resized

    def _later(self, fn, delay=0.25):
        threading.Timer(delay, fn).start()

    def _destroy(self, w):
        if w:
            self._later(lambda: _safe(w.destroy))

    # ------------------------------------------------------------ start
    def run(self) -> None:
        if self.webview:
            try:
                self._make_launcher()
                if self.ctx.settings["tray"] and "--no-tray" not in sys.argv:
                    from .tray import Tray
                    self.ctx.tray = Tray(self.ctx)
                    if not self.ctx.tray.start():
                        self.ctx.tray = None
                self.webview.start(private_mode=False, icon=str(ICON))
                return
            except Exception as exc:        # e.g. the WebView2 runtime is missing
                print(f"pywebview could not start ({exc}); using your browser instead.")
                self.webview = None
        webbrowser.open(self.base + "/launcher")
        threading.Event().wait()            # keep the server alive; Ctrl+C to quit

    @property
    def bg(self) -> str:
        """The theme's background, shown for the moment before a window's page loads."""
        from .ui.theme import theme
        return theme(self.ctx.settings["theme"])["bg"]

    # ------------------------------------------------------------ launcher / bar
    def _make_launcher(self):
        g = self.ctx.settings["launcher"]
        api = _DragApi()
        self.launcher = self.webview.create_window(
            "Circus Entertainment Stream Gear", self.base + "/launcher", width=640, height=520, x=g["x"], y=g["y"],
            resizable=False, frameless=True, easy_drag=False, background_color=self.bg, text_select=False, js_api=api)
        api._w = self.launcher
        self._remember(self.launcher, "launcher")
        self.launcher.events.closing += self._closing_launcher
        self.launcher.events.closed += lambda: setattr(self, "launcher", None)

    def _closing_launcher(self):
        """Alt+F4 / taskbar close: with the tray, hide instead of quitting (False cancels the close)."""
        if self.quitting or not self.ctx.tray:
            return True
        self._hide_launcher()
        return False

    def _hide_launcher(self):
        if self.launcher:
            self.launcher_hidden = True
            _safe(self.launcher.hide)
            self.ctx.tray.tell_once()

    def quit(self) -> None:
        """Tray → Quit: close every window, which ends the app."""
        self.quitting = True
        for name in ("bar", "np", "chat", "settings_win", "counters_win", "add_win", "launcher"):
            w = getattr(self, name, None)
            if w:
                _safe(w.destroy)
        import os
        threading.Timer(1.5, lambda: os._exit(0)).start()

    def _make_bar(self):
        g = self.ctx.settings["bar"]
        api = _DragApi()
        self.bar = self.webview.create_window(
            "Stream Gear · Quick bar", self.base + "/bar", width=540, height=72, x=g["x"], y=g["y"],
            resizable=False, frameless=True, easy_drag=False, on_top=self.ctx.settings["bar_on_top"],
            background_color=self.bg, text_select=False, focus=False, js_api=api)
        api._w = self.bar
        self._remember(self.bar, "bar")
        self.bar.events.shown += lambda: _no_taskbar(self.bar)
        self.bar.events.closed += lambda: setattr(self, "bar", None)

    def show_bar(self) -> None:
        """Start the show → the launcher shrinks to the quick bar."""
        if not self.webview:
            webbrowser.open(self.base + "/bar")
            return
        if not self.bar:
            self._make_bar()
        if self.ctx.tray:                   # the launcher waits hidden, so closing the bar leaves the tray icon
            if self.launcher:
                self.launcher_hidden = True
                _safe(self.launcher.hide)
        else:
            w, self.launcher = self.launcher, None
            self._destroy(w)

    def show_launcher(self) -> None:
        if not self.webview:
            webbrowser.open(self.base + "/launcher")
            return
        if self.launcher:
            self.launcher_hidden = False
            _safe(self.launcher.show)
            _safe(self.launcher.restore)
        else:
            self._make_launcher()
        w, self.bar = self.bar, None
        self._destroy(w)

    def minimize(self, which: str) -> None:
        w = getattr(self, which, None)
        if w:
            _safe(w.minimize)

    def close(self, which: str) -> None:
        if which == "launcher" and self.ctx.tray and not self.quitting:
            self._hide_launcher()
            return
        w = getattr(self, which, None)
        setattr(self, which, None)
        self._destroy(w)

    def set_bar_on_top(self, value: bool) -> None:
        self.ctx.settings["bar_on_top"] = value
        if self.bar:
            _safe(lambda: setattr(self.bar, "on_top", value))

    # ------------------------------------------------------------ settings / chat
    def open_settings(self) -> None:
        if not self.webview:
            webbrowser.open(self.base + "/settings")
            return
        if self.settings_win:
            _safe(self.settings_win.show)
            return
        self.settings_win = self.webview.create_window(
            "Settings · Stream Gear", self.base + "/settings", width=560, height=600, resizable=True,
            min_size=(480, 420), background_color=self.bg)
        self.settings_win.events.closed += lambda: setattr(self, "settings_win", None)

    def open_counters(self) -> None:
        if not self.webview:
            webbrowser.open(self.base + "/counters")
            return
        if self.counters_win:
            _safe(self.counters_win.show)
            _safe(self.counters_win.restore)
            return
        self.counters_win = self.webview.create_window(
            "Counters · Stream Gear", self.base + "/counters", width=620, height=680, resizable=True,
            min_size=(520, 420), background_color=self.bg)
        self.counters_win.events.closed += lambda: setattr(self, "counters_win", None)

    def open_add(self) -> None:
        """The small new-counter card, on top of the game."""
        if not self.webview:
            webbrowser.open(self.base + "/add")
            return
        if self.add_win:
            _safe(lambda: self.add_win.load_url(self.base + "/add"))
            _safe(self.add_win.show)
            return
        self.add_win = self.webview.create_window(
            "New counter · Stream Gear", self.base + "/add", width=460, height=470, resizable=False,
            on_top=True, background_color=self.bg)
        self.add_win.events.closed += lambda: setattr(self, "add_win", None)

    def close_add(self) -> None:
        w, self.add_win = self.add_win, None
        self._destroy(w)

    # ------------------------------------------------------------ Now Playing window
    @property
    def np_open(self) -> bool:
        return self.np is not None

    def toggle_np(self) -> None:
        """The Now Playing box in its own window, for OBS Window Capture. Its title stays the same so OBS finds it."""
        url = self.np_url()
        if self.np:
            self.close("np")
            return
        if not self.webview:
            webbrowser.open(url)
            return
        g = self.ctx.settings["np_window"]
        self.np = self.webview.create_window(
            "Now Playing - Stream Gear", url, width=g["width"], height=g["height"], x=g["x"], y=g["y"],
            resizable=True, min_size=(200, 70), on_top=self.ctx.settings["np_on_top"],
            background_color=self.bg, text_select=False, focus=False)
        self._remember(self.np, "np_window")
        self.np.events.closed += lambda: setattr(self, "np", None)

    def np_url(self) -> str:
        return f"{self.base}/overlay/now-playing?window=1&hidepaused=0&layout={self.ctx.settings['np_layout']}"

    def set_np_layout(self, value: str) -> None:
        self.ctx.settings["np_layout"] = value
        if self.np:
            _safe(lambda: self.np.load_url(self.np_url()))

    def set_np_on_top(self, value: bool) -> None:
        self.ctx.settings["np_on_top"] = value
        if self.np:
            _safe(lambda: setattr(self.np, "on_top", value))

    @property
    def chat_open(self) -> bool:
        return self.chat is not None

    def toggle_chat(self) -> bool:
        """Opens or closes the pop-out chat. False if no channel is set yet."""
        ch = self.ctx.settings["twitch_channel"]
        if not ch:
            return False
        if self.chat:
            self.close("chat")
            return True
        if not self.webview:
            webbrowser.open(twitch.chat_url(ch))
            return True
        g = self.ctx.settings["chat"]
        self.chat = self.webview.create_window(
            f"Twitch Chat · {ch}", twitch.chat_url(ch), width=g["width"], height=g["height"], x=g["x"], y=g["y"],
            resizable=True, min_size=(300, 300), on_top=self.ctx.settings["chat_on_top"], background_color="#18181b")
        self._remember(self.chat, "chat")
        self.chat.events.closed += lambda: setattr(self, "chat", None)
        return True


def _no_taskbar(w) -> None:
    """Keep a small window (the quick bar) out of the taskbar; it's still on screen and in Alt+Tab."""
    def go():
        try:
            w.native.ShowInTaskbar = False
        except Exception:
            pass
    try:
        from System import Action           # pythonnet, there on Windows with pywebview
        w.native.BeginInvoke(Action(go))
    except Exception:
        go()


def _safe(fn):
    try:
        fn()
    except Exception:
        pass
