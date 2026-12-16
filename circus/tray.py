"""The tray icon: Stream Gear keeps running by the clock (overlays and hotkeys still work) when you close
its windows, so it doesn't sit in the taskbar while you stream. Right-click for the menu; Quit ends it."""
from __future__ import annotations

import threading
from pathlib import Path

ICON = Path(__file__).parent / "assets" / "icon.png"


class Tray:
    def __init__(self, ctx):
        self.ctx = ctx
        self.icon = None
        self.told = False

    def start(self) -> bool:
        try:
            import pystray
            from PIL import Image
        except Exception:
            return False
        w = self.ctx.windows
        item, Menu = pystray.MenuItem, pystray.Menu
        menu = Menu(
            item("Open Stream Gear", lambda: w.show_launcher(), default=True),
            item("Quick bar", lambda: w.show_bar()),
            item("Now Playing window", lambda: self.ctx.act_spotify()),
            item("Settings", lambda: w.open_settings()),
            Menu.SEPARATOR,
            item("Quit Stream Gear", lambda: self.quit()),
        )
        self.icon = pystray.Icon("CircusStreamGear", Image.open(ICON), "Circus Entertainment Stream Gear", menu)
        try:
            self.icon.run_detached()
        except Exception:
            threading.Thread(target=self.icon.run, daemon=True, name="tray").start()
        return True

    def tell_once(self) -> None:
        """The first time a window is closed to the tray, say where it went."""
        if self.icon and not self.told:
            self.told = True
            try:
                self.icon.notify("Still running here, so your OBS overlays keep working. Right-click to quit.",
                                 "Stream Gear is in the tray")
            except Exception:
                pass

    def quit(self) -> None:
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass
        self.ctx.windows.quit()
