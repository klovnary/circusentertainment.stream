"""The link to Aspirant's Record (the Path of Exile 2 tracker), when you have it. One-way: Stream Gear
looks for it; Aspirant's Record never needs to know Stream Gear exists.

  Installed?  Found once and remembered: from the running program when it's open (its own exe path),
              else a look in the usual spots (Desktop, Downloads, Documents, Program Files), else the
              path you pick in Settings. No searching the whole PC.
  Running?    The same glance at the running-program list that notices PoE2 starting.
  Ready?      One /hello request when it appears.
While both PoE2 and Aspirant's Record are running, its stream data (map timer, deaths) is read
twice a second for the overlays and for death moments.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

EXE = "aspirantsrecord.exe"
PORT = 47300
BASE = f"http://127.0.0.1:{PORT}"


def _get(path: str, timeout: float = 1.5) -> dict | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(BASE + path, headers={"Cache-Control": "no-store"}),
                                    timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def usual_spots() -> list[Path]:
    home = Path.home()
    spots = [home / "Desktop", home / "Downloads", home / "Documents", home / "OneDrive" / "Desktop",
             home / "OneDrive" / "Documents"]
    for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(env):
            spots.append(Path(os.environ[env]) / "Programs" if env == "LOCALAPPDATA" else Path(os.environ[env]))
    return spots


def find_exe(saved: str = "") -> str:
    """The saved path if it's still there, else a shallow look (two folders deep) in the usual spots."""
    if saved and Path(saved).is_file():
        return saved
    for base in usual_spots():
        try:
            for depth in ("", "*", "*/*"):
                for p in base.glob(f"{depth}/AspirantsRecord.exe" if depth else "AspirantsRecord.exe"):
                    if p.is_file():
                        return str(p)
        except OSError:
            continue
    return ""


class Aspirant:
    def __init__(self, ctx):
        self.ctx = ctx
        self.running = False          # its process is running
        self.hello: dict | None = None
        self.data: dict | None = None  # last /stream/data (html, deaths, toasts)
        self.game_running = False
        self._deaths = None
        self._char = None
        self._started_for_game = False

    @property
    def connected(self) -> bool:
        return self.running and self.hello is not None

    def status(self) -> str:
        if self.connected:
            return f"Connected · v{self.hello.get('version', '?')}"
        if self.running:
            return "Starting…"
        return "Not running" if self.ctx.settings["ar_path"] else "Not found on this PC"

    # called by the watcher every couple of seconds with the running programs
    def seen(self, procs: dict[str, object]) -> None:
        """procs: lower-case exe name -> a psutil process."""
        from .counters import POE2_EXES
        game = any(e in procs for e in POE2_EXES)
        ar = procs.get(EXE)
        if ar is not None:
            if not self.running:
                self.running = True
                try:
                    path = ar.exe()
                    if path and path != self.ctx.settings["ar_path"]:
                        self.ctx.settings["ar_path"] = path      # learned: auto-start knows where it is
                except Exception:
                    pass
                threading.Thread(target=self._say_hello, daemon=True).start()
        else:
            self.running, self.hello, self.data = False, None, None
        if game and not self.game_running:
            self._started_for_game = False
        self.game_running = game
        if game and not self.running and not self._started_for_game and self.ctx.settings["ar_autostart"]:
            self._started_for_game = True
            self.start_hidden()

    def _say_hello(self) -> None:
        for _ in range(15):                    # it may still be starting its server
            h = _get("/hello")
            if h:
                self.hello = h
                return
            time.sleep(1)

    def start_hidden(self) -> bool:
        path = find_exe(self.ctx.settings["ar_path"])
        if not path or sys.platform != "win32":
            return False
        self.ctx.settings["ar_path"] = path
        try:
            subprocess.Popen([path, "--hidden"], cwd=str(Path(path).parent), close_fds=True,
                             creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
            return True
        except OSError:
            return False

    def stream_data(self, layout: str = "card") -> dict | None:
        """For the map-card overlay (asked for by the page) and for deaths."""
        if not self.running:
            return None
        d = _get(f"/stream/data?layout={'strip' if layout == 'strip' else 'card'}", timeout=1.0)
        if d:
            self.data = d
            deaths = d.get("deaths")
            if isinstance(deaths, int):
                if self._deaths is not None and deaths > self._deaths:
                    self.ctx.counters.on_death()
                self._deaths = deaths
            char = d.get("character")           # sent by Aspirant's Record 0.1.30+
            if isinstance(char, str) and char:
                if self._char and char != self._char:
                    from .counters import POE2
                    self.ctx.counters.reset_run(POE2)
                    self.ctx.counters.event(f"New character · {char}", "Counters start again from 0", "moment")
                self._char = char
        return d

    def tick(self) -> None:
        """While playing: keep the death count fresh for moments even with no overlay open."""
        if self.connected and self.game_running:
            self.stream_data()
