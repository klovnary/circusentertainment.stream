"""Counters: silly tallies for chat, in any game.

A counter belongs to a game (matched by the game's exe) and goes up from any of:
  key      a key or mouse button, counted only while that game is the window in front
  hotkey   a global hotkey you press yourself (for things no key can detect, like a great drop)
  command  a Twitch chat command, like !tink (each chatter counts once per 30 seconds)

Each counter keeps three numbers: run (since you last reset it, e.g. a new character), session
(since Stream Gear started or "New session") and all (never reset). Saved in counters.json next to
the settings. Nothing about other keys is ever kept.
"""
from __future__ import annotations

import json
import random
import re
import threading
import time
import uuid
from pathlib import Path

from .keys import key_name

POE2 = "poe2"
POE2_EXES = ["pathofexile_x64steam.exe", "pathofexilesteam.exe", "pathofexile_x64.exe", "pathofexile.exe"]
CHAT_IDLE = 20.0            # seconds with no keys while "typing": assume chat closed
CHAT_WINDOW = 30.0          # seconds: one chat command per chatter per counter
MOMENT_ROLL, MOMENT_FLASK = 2.0, 3.0   # seconds before a death that make a "moment"
TAP_SECONDS = 0.35          # "taps only" counters: a press longer than this is a hold (e.g. sprinting) and doesn't count

QUIPS = {
    "roll": ["Professional floor inspector.", "Dodge first, ask questions later.", "Cardio for the character.",
             "The spacebar has filed a complaint.", "Rolling with it."],
    "": ["Chat, we did it.", "Numbers go up.", "A true milestone.", "Historians will write about this."],
}


def _preset_poe2() -> list[dict]:
    def c(name, **kw):
        base = {"id": uuid.uuid4().hex[:8], "game": POE2, "name": name, "key": None, "hotkey": "", "command": "",
                "goal": 0, "every": 0, "show": True, "moment": "", "taps": False, "run": 0, "session": 0, "all": 0}
        base.update(kw)
        return base
    return [
        c("Rolls", key=0x20, every=500, moment="roll", taps=True),   # holding Space is sprinting
        c("Life flasks downed", key=0x31, every=250, moment="flask"),
        c("Mana flasks downed", key=0x32, every=250, show=False),
        c("Inventory management minigame", key=0x49, every=100, show=False),
        c("Loot goblin", hotkey="Ctrl+Alt+L", command="!tink", every=25),
    ]


def default_data() -> dict:
    return {"games": {POE2: {"name": "Path of Exile 2", "exes": list(POE2_EXES), "chat_key": True, "skin": "poe"}},
            "counters": _preset_poe2()}


def tidy_command(text: str) -> str:
    t = re.sub(r"[^a-z0-9_]", "", (text or "").strip().lstrip("!").lower())[:24]
    return f"!{t}" if t else ""


class Counters:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()
        self.data = default_data()
        if path.exists():
            try:
                saved = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(saved.get("counters"), list) and isinstance(saved.get("games"), dict):
                    self.data = saved
            except (OSError, ValueError):
                pass
        for c in self.data["counters"]:
            c["session"] = 0                 # a new session every time Stream Gear starts
            c.setdefault("taps", c["game"] == POE2 and c["name"] == "Rolls" and c["key"] == 0x20)
        self.events: list[dict] = []         # pop-ups for the overlays
        self._event_id = 0
        self._down: set[int] = set()         # keys held right now (a held key counts once)
        self._pressed: dict[int, tuple] = {}  # taps-only keys: vk -> (pressed at, game)
        self._chat_open = False              # in-game chat is open: don't count typing
        self._chat_at = 0.0                  # last key while chat was open
        self._chat_seen: dict[tuple, float] = {}
        self._last: dict[str, float] = {}    # moment -> time of the last press
        self.capture = None                  # set by the add-counter card: the next key goes here
        self.last_game = ""                  # exe of the last game in front (kept while alt-tabbed)
        self._dirty = False
        self._save_timer = None
        self.save()

    # ------------------------------------------------------------------ games
    def game_for_exe(self, exe: str) -> str:
        exe = (exe or "").lower()
        for gid, g in self.data["games"].items():
            if exe in g.get("exes", []):
                return gid
        return ""

    def ensure_game(self, exe: str) -> str:
        """The game id for this exe, adding it as a new game the first time a counter is made for it."""
        exe = exe.lower()
        with self.lock:
            gid = self.game_for_exe(exe)
            if not gid:
                gid = exe
                pretty = re.sub(r"(_x64|_win64|-win64-shipping|win64-shipping|steam)?\.exe$", "", exe, flags=re.I)
                self.data["games"][gid] = {"name": pretty.replace("_", " ").replace("-", " ").strip().title() or exe,
                                           "exes": [exe], "chat_key": True, "skin": ""}
                self._changed()
            return gid

    def game_name(self, gid: str) -> str:
        return self.data["games"].get(gid, {}).get("name", gid)

    def current_game(self) -> str:
        return self.game_for_exe(self.last_game)

    # ------------------------------------------------------------------ counters
    def list(self, game: str | None = None) -> list[dict]:
        with self.lock:
            return [dict(c) for c in self.data["counters"] if game is None or c["game"] == game]

    def get(self, cid: str) -> dict | None:
        return next((c for c in self.data["counters"] if c["id"] == cid), None)

    def add(self, game: str, name: str, key=None, hotkey: str = "", command: str = "", goal: int = 0,
            every: int = 0, taps: bool = False) -> dict:
        with self.lock:
            c = {"id": uuid.uuid4().hex[:8], "game": game, "name": (name or "Counter").strip()[:40], "key": key,
                 "hotkey": hotkey, "command": tidy_command(command), "goal": max(0, int(goal or 0)),
                 "every": max(0, int(every or 0)), "show": True, "moment": "", "taps": bool(taps),
                 "run": 0, "session": 0, "all": 0}
            self.data["counters"].append(c)
            self._changed()
            return c

    def update(self, cid: str, **fields) -> None:
        with self.lock:
            c = self.get(cid)
            if not c:
                return
            if "command" in fields:
                fields["command"] = tidy_command(fields["command"])
            for k in ("name", "key", "hotkey", "command", "goal", "every", "show", "taps"):
                if k in fields:
                    c[k] = fields[k]
            self._changed()

    def remove(self, cid: str) -> None:
        with self.lock:
            self.data["counters"] = [c for c in self.data["counters"] if c["id"] != cid]
            self._changed()

    def bump(self, cid: str, n: int = 1, who: str = "") -> None:
        with self.lock:
            c = self.get(cid)
            if not c:
                return
            before = c["all"]
            for k in ("run", "session", "all"):
                c[k] = max(0, c[k] + n)
            if c["moment"]:
                self._last[c["moment"]] = time.time()
            if n > 0 and c["every"] and before // c["every"] != c["all"] // c["every"]:
                step = c["all"] // c["every"] * c["every"]
                quip = random.choice(QUIPS.get(c["moment"], QUIPS[""]) or QUIPS[""])
                self.event(f"{step:,} {c['name'].lower()}", quip, "milestone")
            if n > 0 and c["goal"] and c["run"] == c["goal"]:
                self.event(f"Goal reached · {c['name']}", f"{c['goal']:,}", "goal")
            self._changed()

    def reset_run(self, game: str | None = None, cid: str | None = None) -> None:
        """A new character / a new run: the big numbers go back to 0 (session and all are kept)."""
        with self.lock:
            for c in self.data["counters"]:
                if (cid and c["id"] == cid) or (not cid and (game is None or c["game"] == game)):
                    c["run"] = 0
            self._changed()

    def new_session(self) -> None:
        with self.lock:
            for c in self.data["counters"]:
                c["session"] = 0
            self._changed()

    def hotkeys(self) -> dict:
        """{hotkey text: function} for the counters you +1 yourself."""
        out = {}
        for c in self.list():
            if c["hotkey"]:
                out[c["hotkey"]] = (lambda cid=c["id"]: self.bump(cid))
        return out

    # ------------------------------------------------------------------ input
    def on_key(self, vk: int, down: bool, exe: str) -> None:
        """From the key listener. exe is the program in front. Only keys a counter uses are looked at."""
        if not down:
            self._down.discard(vk)
            p = self._pressed.pop(vk, None)
            if p and time.time() - p[0] <= TAP_SECONDS:      # a tap, not a hold
                for c in self.data["counters"]:
                    if c["game"] == p[1] and c["key"] == vk and c.get("taps"):
                        self.bump(c["id"])
            return
        if vk in self._down:
            return                            # key repeat while held
        self._down.add(vk)
        if self.capture:
            fn, self.capture = self.capture, None
            fn(vk)
            return
        if vk in (0x01, 0x02):                # a mouse click: you're playing, not typing
            self._chat_open = False
        game = self.game_for_exe(exe)
        if not game:
            if exe:
                self._chat_open = False
            return
        g = self.data["games"][game]
        now = time.time()
        if self._chat_open and now - self._chat_at > CHAT_IDLE:
            self._chat_open = False           # a guess went stale (e.g. Enter on a menu, not chat)
        if g.get("chat_key", True):
            if vk == 0x0D:                    # Enter opens chat, and sends/closes it
                self._chat_open = not self._chat_open
                self._chat_at = now
                return
            if vk == 0x1B:
                self._chat_open = False
                return
        if self._chat_open:
            self._chat_at = now
            return
        if self._down & {0x11, 0x12}:         # Ctrl/Alt combos
            return
        for c in self.data["counters"]:
            if c["game"] == game and c["key"] == vk:
                if c.get("taps"):
                    self._pressed[vk] = (time.time(), game)     # decided when the key comes back up
                else:
                    self.bump(c["id"])

    def on_chat(self, user: str, text: str) -> None:
        """From the Twitch chat reader."""
        word = (text or "").strip().split(" ")[0].lower()
        if not word.startswith("!"):
            return
        now = time.time()
        for c in self.list():
            if c["command"] and c["command"] == word:
                k = (c["id"], user.lower())
                if now - self._chat_seen.get(k, 0) < CHAT_WINDOW:
                    continue
                self._chat_seen[k] = now
                self.bump(c["id"])
                self.event(f"{c['command']}  ·  {user}", f"{c['name']} {c['run']:,}", "chat", merge=c["id"])

    def on_death(self) -> None:
        """From Aspirant's Record: a death just happened. Turn fresh presses into a moment."""
        now = time.time()
        if now - self._last.get("roll", 0) <= MOMENT_ROLL:
            self.event("Rolled right into it", "", "moment")
        elif now - self._last.get("flask", 0) <= MOMENT_FLASK:
            self.event("The flask did not save you", "", "moment")

    # ------------------------------------------------------------------ pop-ups
    def event(self, text: str, sub: str = "", kind: str = "", merge: str = "") -> None:
        """A pop-up for the overlays. Chat commands from the same counter within a few seconds merge
        into one pop-up ("!tink · 4 chatters") so chat spam doesn't stack."""
        with self.lock:
            now = time.time()
            if merge:
                last = next((e for e in reversed(self.events) if e.get("merge") == merge and now - e["at"] < 6), None)
                if last:
                    last["n"] += 1
                    cmd = text.split("  ·  ")[0]
                    last.update(text=f"{cmd}  ·  {last['n']} chatters", sub=sub, at=now)
                    self._event_id += 1
                    last["id"] = self._event_id
                    return
            self._event_id += 1
            self.events.append({"id": self._event_id, "at": now, "text": text, "sub": sub, "kind": kind,
                                "merge": merge, "n": 1})
            self.events = [e for e in self.events if now - e["at"] < 20][-20:]

    def recent_events(self) -> list[dict]:
        now = time.time()
        return [{k: e[k] for k in ("id", "text", "sub", "kind")} for e in self.events if now - e["at"] < 8]

    # ------------------------------------------------------------------ saving
    def _changed(self) -> None:
        self._dirty = True
        if not self._save_timer:
            self._save_timer = threading.Timer(2.0, self.save)
            self._save_timer.daemon = True
            self._save_timer.start()

    def save(self) -> None:
        with self.lock:
            self._save_timer = None
            text = json.dumps(self.data, indent=1)
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(self.path)
            self._dirty = False
        except OSError:
            pass


def describe(c: dict) -> str:
    """'Space · Ctrl+Alt+L · !tink' — how a counter goes up."""
    parts = []
    if c.get("key") is not None:
        parts.append(key_name(c["key"]) + (" (taps)" if c.get("taps") else ""))
    if c.get("hotkey"):
        parts.append(c["hotkey"])
    if c.get("command"):
        parts.append(c["command"])
    return " · ".join(parts) or "Buttons only"
