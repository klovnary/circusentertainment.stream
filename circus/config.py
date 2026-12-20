"""Where things live, and your settings: a small JSON file in your own app-data folder.

Nothing personal ships with the app. Your Twitch channel, OBS location and window spots are
saved only on your PC (%APPDATA%\\Circus Entertainment Stream Gear\\settings.json), so anyone
else who downloads it starts blank and sets their own.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP_NAME = "Circus Entertainment Stream Gear"


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


DEFAULTS = {
    "twitch_channel": "",             # empty until you set it: the app asks on first use
    "twitch_target": "channel",       # channel | manager  (what the Twitch button opens)
    "obs_path": "",                   # empty = find obs64.exe automatically
    "start_set": ["spotify", "obs", "twitch"],   # what "Start the show" opens
    "spotify_tracking": True,         # read the current song from Windows' media info
    "spotify_app": "spotify",         # only follow this app; "" follows whatever Windows says is playing
    "hotkeys": True,                  # the global hotkeys below work while a game has focus
    "keys": {"spotify": "Ctrl+Alt+1", "obs": "Ctrl+Alt+2", "twitch": "Ctrl+Alt+3", "chat": "Ctrl+Alt+4",
             "add_counter": "Ctrl+Alt+N"},  # all changeable in Settings → Hotkeys
    "counters_on": True,              # listen for the counters' keys while their game is in front
    "chat_commands": True,            # read Twitch chat (anonymously) for counter commands like !tink
    "ar_path": "",                    # Aspirant's Record's exe, learned when it runs (or set in Settings)
    "ar_autostart": True,             # start Aspirant's Record hidden when Path of Exile 2 opens
    "bar_on_top": True,
    "chat_on_top": False,
    "np_on_top": False,              # the Now Playing window
    "theme": "slate",                # slate | sage | clay  (Settings → Look)
    "np_layout": "auto",             # auto (strip when the window is wide) | card | strip
    "port": 17608,                    # fixed, so OBS browser-source links keep working
    "check_updates": True,
    "tray": True,
    "start_menu": True,               # a "Stream Gear" Start menu shortcut, so Windows Search finds it
    "shortcut_target": "",            # the exe that shortcut points at (to notice a moved exe)                     # closing the launcher keeps Stream Gear running in the tray
    "launcher": {"x": None, "y": None},
    "bar": {"x": None, "y": None},
    "chat": {"width": 380, "height": 640, "x": None, "y": None},
    "np_window": {"width": 390, "height": 130, "x": None, "y": None},
}

TOOLS = {"spotify": "Now Playing", "obs": "OBS", "twitch": "Twitch", "chat": "Twitch Chat"}


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "settings.json"
        self.data = json.loads(json.dumps(DEFAULTS))
        if self.path.exists():
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                for k, v in saved.items():
                    if isinstance(v, dict) and isinstance(self.data.get(k), dict):
                        self.data[k].update(v)
                    else:
                        self.data[k] = v
            except (OSError, ValueError):
                pass                      # a broken settings file falls back to defaults

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
        self.save()

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        tmp.replace(self.path)
