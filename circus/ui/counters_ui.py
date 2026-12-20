"""The counters window (/counters), the new-counter card (/add, the hotkey over your game) and the
JSON the counters and map-card overlays read."""
from __future__ import annotations

from nicegui import ui

from .. import __version__
from ..counters import describe, tidy_command
from ..keys import format_hotkey, key_name
from .theme import CSS, KEYS, theme, theme_style, esc


def _look(ctx) -> dict:
    t = theme(ctx.settings["theme"])
    return {k: t[k] for k in KEYS}


# ---------------------------------------------------------------- JSON for overlays
def counters_json(ctx, game: str = "current") -> dict:
    cs = ctx.counters
    gid = cs.current_game() if game in ("", "current") else game
    rows = [c for c in cs.list(gid) if c["show"]] if gid else []
    g = cs.data["games"].get(gid, {})
    return {"game": cs.game_name(gid) if gid else "", "skin": g.get("skin", ""),
            "counters": [{"id": c["id"], "name": c["name"], "run": c["run"], "session": c["session"],
                          "all": c["all"], "goal": c["goal"]} for c in rows],
            "events": cs.recent_events(), "theme": _look(ctx), "v": __version__}


def poe_json(ctx, layout: str = "card") -> dict:
    d = ctx.aspirant.stream_data(layout) if ctx.aspirant.running else None
    from ..counters import POE2
    shown = [{"id": c["id"], "name": c["name"], "run": c["run"], "goal": c["goal"]}
             for c in ctx.counters.list(POE2) if c["show"]]
    out = {"ok": bool(d), "theme": _look(ctx), "v": __version__, "events": ctx.counters.recent_events(),
           "counters": shown}
    if d:
        out.update(html=d.get("html", ""), deaths=d.get("deaths"), toasts=d.get("toasts", []))
    return out


# ---------------------------------------------------------------- small helpers
def _head(ctx) -> None:
    ui.add_head_html(CSS + theme_style(ctx.settings["theme"]) + """
<style>
.cw { color: var(--text); font-family: 'Inter','Segoe UI',sans-serif; font-size: 13px; padding: 14px 16px; }
.cw h1 { font-weight: 600; font-size: 19px; line-height: 1.3; margin: 0; letter-spacing: 0; }
.cw .sub { color: var(--muted); }
.cc { border: 1px solid var(--line); border-radius: 8px; background: var(--panel); padding: 8px 10px; box-sizing: border-box; }
.cc .nm { font-weight: 600; font-size: 14px; }
.cc .how { color: var(--muted); font-size: 11.5px; }
.cc .big { font-size: 22px; font-weight: 600; font-variant-numeric: tabular-nums; min-width: 64px; text-align: right; }
.cc .sm { color: var(--muted); font-size: 11px; text-align: right; white-space: nowrap; }
.pill { display: inline-flex; align-items: center; height: 26px; padding: 0 10px; border-radius: 6px; border: 1px solid var(--border);
        background: var(--tile); color: var(--text); font-size: 12px; cursor: pointer; }
.pill.on { border-color: var(--accent); color: var(--accent); }
.st2 { font-size: 11px; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: var(--accent); margin-top: 12px; }
</style>""")
    ui.query("body").style("overflow:auto")


class KeyCatcher:
    """'Press a key…': the next key you press (in any window) is taken as the counter's key."""

    def __init__(self, ctx, label: ui.label, on_key=None):
        self.ctx, self.label, self.on_key = ctx, label, on_key
        self.vk = None
        self._got = None
        ui.timer(0.2, self._poll)

    def arm(self) -> None:
        if not self.ctx.keys.running:
            ui.notify("Key counting is off (Settings → Counters), so keys can't be picked right now.", type="warning")
            return
        self.label.set_text("Press the key now…")
        self.ctx.counters.capture = lambda vk: setattr(self, "_got", vk)

    def clear(self) -> None:
        self.vk = None
        self.label.set_text("No key")

    def _poll(self) -> None:
        if self._got is not None:
            self.vk, self._got = self._got, None
            self.label.set_text(key_name(self.vk))
            if self.on_key:
                self.on_key(self.vk)


def _hotkey_ok(text: str) -> str | None:
    """Tidy hotkey, '' for none, None if it isn't usable."""
    text = (text or "").strip()
    if not text:
        return ""
    return format_hotkey(text) or None


# ---------------------------------------------------------------- the new-counter card
def add_page(ctx) -> None:
    _head(ctx)
    cs = ctx.counters
    exe = ctx.add_open_for
    gid = cs.game_for_exe(exe) if exe else ""
    games = {g: v["name"] for g, v in cs.data["games"].items()}
    if exe and not gid:
        games = {"__new__": f"{exe} (new game)", **games}
    pick = gid or ("__new__" if exe else next(iter(games), ""))

    with ui.column().classes("cw w-full gap-2"):
        ui.html('<h1>New counter</h1><div class="sub">For the game you were just playing. '
                'It counts only while that game is in front.</div>', sanitize=False)
        game = ui.select(games, value=pick, label="Game").props("dark dense outlined").classes("w-full")
        name = ui.input("Name", placeholder="Jumps, Times I fell off, Loot goblin…").props("dark dense outlined autofocus") \
            .classes("w-full")
        ui.html('<div class="st2">It goes up from (any you like)</div>', sanitize=False)
        with ui.row().classes("items-center gap-2 w-full"):
            ui.label("A key in the game:").classes("text-xs").style("color:var(--muted);min-width:118px")
            kl = ui.label("No key").style("font-weight:600")
            catcher = KeyCatcher(ctx, kl)
            ui.button("Press a key…", on_click=catcher.arm).props("flat dense color=primary")
            ui.button("Clear", on_click=catcher.clear).props("flat dense color=grey")
        taps = ui.checkbox("Taps only: holding the key doesn't count (e.g. hold to sprint)").props("dark dense color=primary")
        with ui.row().classes("items-center gap-2 w-full no-wrap"):
            hk = ui.input("My hotkey (+1)", placeholder="Ctrl+Alt+L").props("dark dense outlined").classes("w-1/2")
            cmd = ui.input("Chat command", placeholder="!tink").props("dark dense outlined").classes("w-1/2")
        with ui.row().classes("items-center gap-2 w-full no-wrap"):
            goal = ui.number("Goal (optional)", min=0, step=1, format="%d").props("dark dense outlined").classes("w-1/2")
            every = ui.number("Pop-up every (optional)", min=0, step=1, format="%d").props("dark dense outlined").classes("w-1/2")

        def save():
            h = _hotkey_ok(hk.value)
            if h is None:
                ui.notify("That hotkey needs Ctrl, Alt or Win, like Ctrl+Alt+L.", type="warning")
                return
            if not (name.value or "").strip():
                ui.notify("Give it a name.", type="warning")
                return
            g = game.value
            if g == "__new__":
                g = cs.ensure_game(exe)
            if not g:
                ui.notify("Play a game first, then press the hotkey, or pick a game above.", type="warning")
                return
            cs.add(g, name.value, key=catcher.vk, hotkey=h, command=tidy_command(cmd.value or ""),
                   goal=int(goal.value or 0), every=int(every.value or 0), taps=bool(taps.value))
            ctx.hotkeys_changed()
            ctx.toast(f"New counter: {name.value.strip()}")
            ctx.windows.close_add()

        with ui.row().classes("w-full justify-end gap-2 mt-1"):
            ui.button("Cancel", on_click=lambda: ctx.windows.close_add()).props("flat dense color=grey")
            ui.button("Add counter", on_click=save).props("unelevated dense color=primary text-color=dark")


# ---------------------------------------------------------------- the counters window
def counters_page(ctx) -> None:
    from .pages import obs_link, wire_copy
    _head(ctx)
    wire_copy(lambda t: ui.notify(t, position="bottom", timeout=5000))
    cs = ctx.counters
    state = {"game": cs.current_game() or next(iter(cs.data["games"]), "")}
    nums: dict[str, ui.html] = {}

    with ui.column().classes("cw w-full gap-2"):
        with ui.row().classes("w-full items-center"):
            ui.html('<h1>Counters</h1>', sanitize=False)
            ui.space()
            ui.button("New counter", on_click=lambda: (setattr(ctx, "add_open_for", _exe_of(state["game"])),
                                                       ctx.windows.open_add())).props("flat dense color=primary")
        ui.html('<div class="sub">The big number is this run (reset it for a new character). '
                'Small: this stream · all time.</div>', sanitize=False)
        games = ui.select({}, label="Game").props("dark dense outlined").classes("w-full")
        body = ui.column().classes("w-full gap-2")

    def _exe_of(gid):
        g = cs.data["games"].get(gid, {})
        return (g.get("exes") or [""])[0]

    def refresh_games():
        games.options = {g: v["name"] for g, v in cs.data["games"].items()}
        games.value = state["game"]
        games.update()

    def on_game(e):
        state["game"] = e.value
        build()

    games.on_value_change(on_game)

    def build():
        nums.clear()
        body.clear()
        gid = state["game"]
        g = cs.data["games"].get(gid)
        with body:
            if not g:
                ui.label("No games yet. Play one and press your new-counter hotkey.").style("color:var(--muted)")
                return
            rows = cs.list(gid)
            if not rows:
                ui.label("No counters for this game yet.").style("color:var(--muted)")
            for c in rows:
                _card(c)
            with ui.row().classes("gap-2 mt-1"):
                ui.button("Reset for a new character / run",
                          on_click=lambda: (cs.reset_run(gid), ui.notify("Run numbers reset."))).props("flat dense color=primary")
                ui.button("New session", on_click=lambda: (cs.new_session(), ui.notify("Session numbers reset."))) \
                    .props("flat dense color=primary")
            ui.switch("Enter opens chat in this game (don't count while typing)", value=g.get("chat_key", True),
                      on_change=lambda e: (g.__setitem__("chat_key", e.value), cs._changed())).props("dark dense color=primary")

            # overlays
            ui.html('<div class="st2">On stream</div>', sanitize=False)
            base = f"http://127.0.0.1:{ctx.port}"
            skin = "&skin=game" if g.get("skin") else ""
            links = (obs_link(f"{base}/overlay/counters?layout=card{skin}", 320, 240, "Counters - card", "Counters card", "olink")
                     + obs_link(f"{base}/overlay/counters?layout=strip{skin}", 880, 90, "Counters - strip", "Counters strip", "olink"))
            if gid == "poe2":
                links += (obs_link(f"{base}/overlay/poe-map?skin=game", 400, 480, "PoE map card", "Map card + counters", "olink")
                          + obs_link(f"{base}/overlay/poe-map?layout=strip&skin=game", 1100, 120, "PoE map strip", "Map strip + counters", "olink"))
            ui.html(f'<div class="olinks" style="flex-wrap:wrap">{links}</div>'
                    '<div class="hint">Click one to copy its link. In OBS: <b>+</b> → <b>Browser</b> → paste it as the URL, and set '
                    'the width and height shown on the button. They show the counters ticked "On stream" for '
                    'the game you\'re playing, with milestone and chat pop-ups. '
                    + ('Path of Exile overlays use the game look; add <code>&amp;skin=theme</code> for your Stream Gear '
                       'colours. The map card has the counters built in (add <code>&amp;counters=0</code> to leave them out), '
                       'so you only need one overlay; it needs Aspirant\'s Record running.' if gid == "poe2" else
                       'Add <code>&amp;skin=theme</code> or leave it: games without their own look use your theme.')
                    + '</div>', sanitize=False)

    def _card(c):
        with ui.column().classes("cc w-full gap-1"):
            with ui.row().classes("w-full items-center no-wrap gap-2"):
                with ui.column().classes("gap-0").style("flex:1;min-width:0"):
                    ui.label(c["name"]).classes("nm")
                    ui.label(describe(c)).classes("how")
                ui.button("−", on_click=lambda cid=c["id"]: cs.bump(cid, -1)).props("flat dense color=grey")
                nums[c["id"]] = ui.html("", sanitize=False)
                ui.button("+", on_click=lambda cid=c["id"]: cs.bump(cid, 1)).props("flat dense color=primary")
            with ui.expansion("Edit").props("dense dark").classes("w-full").style("color:var(--muted)"):
                nm = ui.input("Name", value=c["name"]).props("dark dense outlined").classes("w-full")
                with ui.row().classes("items-center gap-2"):
                    ui.label("Key:").style("color:var(--muted)")
                    kl = ui.label(key_name(c["key"]) if c["key"] is not None else "No key").style("font-weight:600")
                    catcher = KeyCatcher(ctx, kl, on_key=lambda vk, cid=c["id"]: cs.update(cid, key=vk))
                    catcher.vk = c["key"]
                    ui.button("Change…", on_click=catcher.arm).props("flat dense color=primary")
                    ui.button("No key", on_click=lambda cid=c["id"], cat=catcher: (cat.clear(), cs.update(cid, key=None))) \
                        .props("flat dense color=grey")
                tp = ui.checkbox("Taps only: holding the key doesn't count (e.g. hold to sprint)", value=c.get("taps", False)) \
                    .props("dark dense color=primary")
                with ui.row().classes("w-full no-wrap gap-2"):
                    hk = ui.input("Hotkey (+1)", value=c["hotkey"]).props("dark dense outlined").classes("w-1/2")
                    cm = ui.input("Chat command", value=c["command"]).props("dark dense outlined").classes("w-1/2")
                with ui.row().classes("w-full no-wrap gap-2"):
                    gl = ui.number("Goal", value=c["goal"], min=0, format="%d").props("dark dense outlined").classes("w-1/2")
                    ev = ui.number("Pop-up every", value=c["every"], min=0, format="%d").props("dark dense outlined").classes("w-1/2")
                sh = ui.switch("On stream (shown on the overlay)", value=c["show"]).props("dark dense color=primary")

                def save(cid=c["id"], nm=nm, hk=hk, cm=cm, gl=gl, ev=ev, sh=sh, tp=tp):
                    h = _hotkey_ok(hk.value)
                    if h is None:
                        ui.notify("That hotkey needs Ctrl, Alt or Win, like Ctrl+Alt+L.", type="warning")
                        return
                    cs.update(cid, name=(nm.value or "Counter").strip()[:40], hotkey=h, command=cm.value or "",
                              goal=int(gl.value or 0), every=int(ev.value or 0), show=bool(sh.value),
                              taps=bool(tp.value))
                    ctx.hotkeys_changed()
                    ui.notify("Saved.")
                    build()

                def delete(cid=c["id"]):
                    cs.remove(cid)
                    ctx.hotkeys_changed()
                    build()

                with ui.row().classes("w-full justify-between"):
                    ui.button("Delete", on_click=delete).props("flat dense color=negative")
                    ui.button("Save", on_click=save).props("unelevated dense color=primary text-color=dark")

    def tick():
        for c in cs.list(state["game"]):
            h = nums.get(c["id"])
            if h:
                h.set_content(f'<div class="big">{c["run"]:,}</div><div class="sm">{c["session"]:,} · {c["all"]:,}</div>')
        # a counter made from the hotkey card shows up here
        if set(nums) != {c["id"] for c in cs.list(state["game"])} or set(games.options) != set(cs.data["games"]):
            refresh_games()
            build()

    refresh_games()
    build()
    ui.timer(1.0, tick)
