"""Circus Entertainment Stream Gear: a launcher for your stream tools.

Run:  python -m circus            (opens the launcher window)
      python -m circus --browser  (no app window: prints links to open in your browser)
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from nicegui import app as ng_app, ui

from . import __version__, obs, twitch
from .aspirant import Aspirant
from .config import Settings, data_dir
from .counters import Counters
from .keys import KeyListener, foreground_exe
from .twitchchat import ChatReader
from .hotkeys import Hotkeys
from .nowplaying import NowPlaying
from .ui.counters_ui import add_page, counters_page, counters_json, poe_json
from .ui.pages import bar_page, launcher_page, settings_page
from .ui.theme import DEFAULT_THEME, KEYS, THEMES, theme
from .updater import Updater
from .windows import Windows

ASSETS = Path(__file__).parent / "assets"


class Context:
    def __init__(self):
        self.settings = Settings()
        self.np = NowPlaying(self.settings)
        self.windows: Windows | None = None
        self.updater: Updater | None = None
        self.hotkeys: Hotkeys | None = None
        self.port = self.settings["port"]
        self.show_started = 0.0
        self.port_note = ""
        self.tray = None                    # the tray icon, when it's on
        self.counters = Counters(data_dir() / "counters.json")
        self.aspirant = Aspirant(self)
        self.chat_reader = ChatReader(lambda: self.settings["twitch_channel"] if self.settings["chat_commands"] else "",
                                      self.counters.on_chat)
        self.keys = KeyListener(self._on_key)
        self.add_open_for = ""              # the game the add-counter card is making a counter for
        self._toast = ("", 0.0)
        self._obs = (0.0, False)

    # ------------------------------------------------------------ counters, hotkeys, watching games
    def _on_key(self, vk: int, down: bool) -> None:
        c = self.counters
        if not down:
            c.on_key(vk, False, "")
            return
        # only ask which program is in front for keys that matter (a counter's key, Enter/Esc, or a capture)
        if c.capture or vk in (0x0D, 0x1B, 0x01, 0x02) or any(x["key"] == vk for x in c.data["counters"]):
            c.on_key(vk, True, foreground_exe())
        else:
            c.on_key(vk, True, "")

    def hotkey_bindings(self) -> dict:
        if not self.settings["hotkeys"]:
            return {}
        k = self.settings["keys"]
        out = {k.get("spotify", ""): self.act_spotify, k.get("obs", ""): self.act_obs,
               k.get("twitch", ""): self.act_twitch, k.get("chat", ""): self.act_chat,
               k.get("add_counter", ""): self.act_add_counter}
        out.update(self.counters.hotkeys())
        return {t: f for t, f in out.items() if t}

    def hotkeys_changed(self) -> None:
        if self.hotkeys:
            self.hotkeys.reload()

    def act_add_counter(self) -> None:
        """The add-counter card, for the game in front right now (or the last one played)."""
        exe = foreground_exe()
        if exe and not _ours(exe):
            self.counters.last_game = exe
        self.add_open_for = self.counters.last_game
        if self.windows:
            self.windows.open_add()

    def watch(self) -> None:
        """Every 2 seconds: which game is in front (kept while you alt-tab) and whether PoE2 or
        Aspirant's Record are running. A glance at the running-program list; nothing is searched."""
        import psutil
        while True:
            try:
                exe = foreground_exe()
                if exe and not _ours(exe):
                    self.counters.last_game = exe
                procs = {}
                for p in psutil.process_iter(["name"]):
                    n = (p.info["name"] or "").lower()
                    if n:
                        procs[n] = p
                self.aspirant.seen(procs)
                self.aspirant.tick()
            except Exception as e:
                print("watcher:", e)
            time.sleep(2)

    # ------------------------------------------------------------ little helpers
    def toast(self, text: str, seconds: float = 4) -> None:
        self._toast = (text, time.monotonic() + seconds)

    def toast_text(self) -> str:
        text, until = self._toast
        return text if time.monotonic() < until else ""

    def obs_running(self) -> bool:
        now = time.monotonic()
        if now - self._obs[0] > 3:
            self._obs = (now, obs.running())
        return self._obs[1]

    def set_theme(self, name: str) -> None:
        """Settings → Look. The launcher and quick bar pick it up on their next redraw (within a second),
        the Now Playing window and OBS overlays on their next poll."""
        if name in THEMES:
            self.settings["theme"] = name

    def overlay_url(self, layout: str = "card") -> str:
        base = f"http://127.0.0.1:{self.port}/overlay/now-playing"
        return base + ("?layout=strip" if layout == "strip" else "")

    def open_data_folder(self) -> None:
        folder = str(data_dir())
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                import webbrowser
                webbrowser.open("file://" + folder)
        except OSError:
            pass

    # ------------------------------------------------------------ the four tools
    def act_spotify(self) -> None:
        """Spotify tile / Ctrl+Alt+1: open or close the Now Playing window (and make sure tracking is on)."""
        if self.np.available and not self.np.tracking:
            self.np.set_tracking(True)
        if self.windows:
            self.windows.toggle_np()
            if not self.np.available:
                self.toast("Song info needs Windows 10 or newer.")

    def act_obs(self) -> None:
        result = obs.launch(self.settings)
        self._obs = (0.0, False)
        self.toast({"started": "Opening OBS…", "running": "OBS is already open.",
                    "missing": "OBS not found. Set its location in Settings."}[result])
        if result == "missing" and self.windows:
            self.windows.open_settings()

    def act_twitch(self) -> None:
        if not twitch.open_twitch(self.settings):
            self.toast("Set your Twitch channel in Settings first.")
            if self.windows:
                self.windows.open_settings()

    def act_aspirant(self) -> None:
        """Aspirant's Record tile: open its window (it swaps out a hidden copy by itself)."""
        import subprocess
        from .aspirant import find_exe
        path = find_exe(self.settings["ar_path"])
        if not path:
            self.toast("Aspirant's Record wasn't found. Point to it in Settings.")
            if self.windows:
                self.windows.open_settings()
            return
        self.settings["ar_path"] = path
        try:
            subprocess.Popen([path], cwd=str(Path(path).parent), close_fds=True)
            self.toast("Opening Aspirant's Record…")
        except OSError:
            self.toast("Couldn't open Aspirant's Record.")

    def act_chat(self) -> None:
        if self.windows and not self.windows.toggle_chat():
            self.toast("Set your Twitch channel in Settings first.")
            self.windows.open_settings()

    def start_show(self) -> None:
        want = self.settings["start_set"]
        if "spotify" in want:
            if self.np.available and not self.np.tracking:
                self.np.set_tracking(True)
            if self.windows and not self.windows.np_open:
                self.windows.toggle_np()
        if "obs" in want:
            obs.launch(self.settings)
        if "twitch" in want:
            twitch.open_twitch(self.settings)
        if "chat" in want and self.windows and not self.windows.chat_open:
            self.windows.toggle_chat()
        self.show_started = time.time()
        if self.windows:
            self.windows.show_bar()


def port_free(port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


_NOT_GAMES = {"explorer.exe", "obs64.exe", "obs32.exe", "discord.exe", "spotify.exe", "chrome.exe", "msedge.exe",
              "firefox.exe", "brave.exe", "opera.exe", "steam.exe", "steamwebhelper.exe", "searchhost.exe",
              "shellexperiencehost.exe", "startmenuexperiencehost.exe", "applicationframehost.exe", "taskmgr.exe",
              "circusstreamgear.exe", "aspirantsrecord.exe", "python.exe", "pythonw.exe", "code.exe",
              "windowsterminal.exe", "lockapp.exe"}


def _ours(exe: str) -> bool:
    """Programs that aren't games (and Stream Gear itself): never 'the game in front'."""
    return exe.lower() in _NOT_GAMES


def close_other_copies() -> int:
    """Only one Stream Gear at a time. An older copy left running (say, from before an update) would keep
    the OBS port, so OBS would talk to it instead of this one and show nothing. Opening the app again
    closes the other copy and takes over. Returns how many were closed."""
    if not (getattr(sys, "frozen", False) and sys.platform == "win32"):
        return 0
    import psutil
    me = psutil.Process()
    mine = {me.pid} | {c.pid for c in me.children(recursive=True)}
    p = me
    while p is not None:                     # the one-file exe runs as a small launcher process plus the app
        mine.add(p.pid)
        try:
            p = p.parent() if p.name().lower() == me.name().lower() else None
        except psutil.Error:
            p = None
    others = []
    for proc in psutil.process_iter(["name", "pid"]):
        try:
            if proc.info["pid"] not in mine and (proc.info["name"] or "").lower() == me.name().lower():
                others.append(proc)
        except psutil.Error:
            pass
    for proc in others:
        try:
            proc.terminate()
        except psutil.Error:
            pass
    psutil.wait_procs(others, timeout=5)
    return len(others)


def main() -> None:
    ctx = Context()
    closed = close_other_copies()
    for _ in range(20 if closed else 0):     # give Windows a moment to free the port
        if port_free(ctx.port):
            break
        time.sleep(0.25)
    if not port_free(ctx.port):
        ctx.port = free_port()          # another program has it: the OBS link changes until it's free again
        ctx.port_note = (f"Port {ctx.settings['port']} is busy (another program has it), so OBS links use {ctx.port} "
                         f"for now. Overlays already in OBS won't update until Stream Gear gets {ctx.settings['port']} back.")
    ctx.np.start()
    from .shortcut import sync as sync_shortcut
    sync_shortcut(ctx.settings)

    if ctx.settings["check_updates"]:
        ctx.updater = Updater(lambda: os._exit(0))
        ctx.updater.start()

    ng_app.add_static_files("/fonts", ASSETS / "fonts")

    @ui.page("/launcher", title="Circus Entertainment Stream Gear")
    def _launcher():
        launcher_page(ctx)

    @ui.page("/bar", title="Quick bar")
    def _bar():
        bar_page(ctx)

    @ui.page("/settings", title="Settings")
    def _settings():
        settings_page(ctx)

    @ui.page("/counters", title="Counters")
    def _counters():
        counters_page(ctx)

    @ui.page("/add", title="New counter")
    def _add():
        add_page(ctx)

    api = FastAPI()

    @api.get("/np.json")
    def _np():
        t = theme(ctx.settings["theme"])
        look = {k: t[k] for k in KEYS}
        look["name"] = ctx.settings["theme"] if ctx.settings["theme"] in THEMES else DEFAULT_THEME
        return JSONResponse({**ctx.np.snapshot(), "v": __version__, "theme": look}, headers={"Cache-Control": "no-store"})

    @api.get("/np/cover")
    def _cover():
        c = ctx.np.cover
        if not c["bytes"]:
            return Response(status_code=404)
        return Response(c["bytes"], media_type=c["type"], headers={"Cache-Control": "no-store"})

    @api.get("/counters.json")
    def _counters_json(game: str = "current"):
        return JSONResponse(counters_json(ctx, game), headers={"Cache-Control": "no-store"})

    @api.get("/poe.json")
    def _poe_json(layout: str = "card"):
        return JSONResponse(poe_json(ctx, layout), headers={"Cache-Control": "no-store"})

    @api.get("/overlay/counters")
    def _ov_counters():
        return HTMLResponse((ASSETS / "overlay" / "counters.html").read_text(encoding="utf-8"),
                            headers={"Cache-Control": "no-store"})

    @api.get("/overlay/poe-map")
    def _ov_poe():
        return HTMLResponse((ASSETS / "overlay" / "poe-map.html").read_text(encoding="utf-8"),
                            headers={"Cache-Control": "no-store"})

    @api.get("/overlay/now-playing")
    def _overlay():
        return HTMLResponse((ASSETS / "overlay" / "now-playing.html").read_text(encoding="utf-8"),
                            headers={"Cache-Control": "no-store"})

    ui.run_with(api, title="Circus Entertainment Stream Gear", favicon=ASSETS / "icon.png", dark=True,
                show_welcome_message=False, reconnect_timeout=10)
    from .guard import LocalOnly
    server = uvicorn.Server(uvicorn.Config(LocalOnly(api, ctx.port), host="127.0.0.1", port=ctx.port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True, name="ui-server").start()
    while not server.started:
        time.sleep(0.05)

    base = f"http://127.0.0.1:{ctx.port}"
    ctx.windows = Windows(ctx, base)
    ctx.hotkeys = Hotkeys(ctx.hotkey_bindings)
    ctx.hotkeys.start()
    if ctx.settings["counters_on"]:
        ctx.keys.start()
    ctx.chat_reader.start()
    threading.Thread(target=ctx.watch, daemon=True, name="watcher").start()

    if "--browser" in sys.argv:
        print(f"Launcher:  {base}/launcher\nQuick bar: {base}/bar\nSettings:  {base}/settings\n"
              f"OBS overlay (Browser source): {ctx.overlay_url()}\nCtrl+C to quit.")
        ctx.windows.webview = None
        threading.Event().wait()
    else:
        ctx.windows.run()


if __name__ == "__main__":
    main()
