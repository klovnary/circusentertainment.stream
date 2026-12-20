"""The pages: /launcher, /bar (quick bar) and /settings.

The launcher and bar are one HTML block redrawn every second from the app's state. Clicks come
back as small events (emitEvent), so redrawing never loses a button.
"""
from __future__ import annotations

import time

from nicegui import ui

from .. import __version__, obs, twitch
from ..config import TOOLS
from ..keys import format_hotkey
from .theme import BOOK, CHAT, CLOSE, TALLY, CSS, FIT_JS, FULL, KEYS, MIN, MUSIC, REC, SKIP, THEMES, TV, clock, esc, icon, theme, theme_style


def _shell(ctx) -> ui.html:
    ui.add_head_html(CSS + FIT_JS + theme_style(ctx.settings["theme"]))
    return ui.html("", sanitize=False).classes("w-full")


def _wire(ctx, which: str) -> None:
    """Events every window page understands."""
    ui.on("spotify", ctx.act_spotify)
    ui.on("obs", ctx.act_obs)
    ui.on("twitch", ctx.act_twitch)
    ui.on("chat", ctx.act_chat)
    ui.on("counters", lambda: ctx.windows.open_counters())
    ui.on("aspirant", ctx.act_aspirant)
    ui.on("settings", lambda: ctx.windows.open_settings())
    ui.on("min", lambda: ctx.windows.minimize(which))
    ui.on("close", lambda: ctx.windows.close(which))


# ---------------------------------------------------------------- launcher
def launcher_page(ctx) -> None:
    root = _shell(ctx)
    _wire(ctx, "launcher")
    ui.on("show", ctx.start_show)
    ui.on("update", lambda: ctx.updater and ctx.updater.install())

    def said(text):
        ctx.toast(text, 7)
        draw()

    wire_copy(said)

    def draw():
        root.set_content(render_launcher(ctx))

    draw()
    ui.timer(1.0, draw)


def obs_link(url: str, w: int, h: int, layer: str, label: str, cls: str) -> str:
    """A button that copies an overlay link. Paste it into OBS: + → Browser → URL, with this width and height."""
    import json
    arg = esc(json.dumps({"url": url, "w": w, "h": h}))
    return (f'<a class="{cls}" onclick="emitEvent(\'copylink\', {arg})" '
            f'title="Copy the link, then in OBS: + → Browser → paste it as the URL, size {w} × {h}">'
            f'{esc(label)}<span class="sz">{w}×{h}</span></a>')


def copy_text(text: str) -> bool:
    """Put text on the Windows clipboard from the app itself (the page's own clipboard can be blocked)."""
    import sys
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalLock.argtypes = (wintypes.HGLOBAL,); k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    u32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
    data = text.encode("utf-16-le") + b"\x00\x00"
    for _ in range(5):                                   # another program may hold the clipboard a moment
        if u32.OpenClipboard(None):
            break
        import time
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, len(data))           # GMEM_MOVEABLE
        p = k32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k32.GlobalUnlock(h)
        return bool(u32.SetClipboardData(13, h))         # CF_UNICODETEXT
    finally:
        u32.CloseClipboard()


def wire_copy(say) -> None:
    """Handle the copy buttons on this page. say(text) shows the result."""
    def go(e):
        a = e.args if isinstance(e.args, dict) else (e.args[0] if isinstance(e.args, (list, tuple)) and e.args else {})
        url, w, h = a.get("url", ""), a.get("w"), a.get("h")
        if not url:
            return
        if not copy_text(url):
            ui.clipboard.write(url)
        say(f"Link copied. In OBS: + → Browser → paste it as the URL, width {w}, height {h}.")
    ui.on("copylink", go)


def _tile(event, ic, name, sub, state, on, key, quiet=False) -> str:
    return (f'<a class="tile{" quiet" if quiet else ""}" onclick="emitEvent(\'{event}\')">'
            f'<span class="ic">{ic}</span>'
            f'<span class="tx"><span class="n">{esc(name)}</span><span class="s">{esc(sub)}</span></span>'
            f'<span class="st"><span class="state{" on" if on else ""}"><span class="dot {"on" if on else "off"}"></span>{esc(state)}</span>'
            f'<span class="key">{key}</span></span></a>')


def render_launcher(ctx) -> str:
    s, np = ctx.settings, ctx.np
    ch = s["twitch_channel"]
    obs_on = ctx.obs_running()
    keys = {k: (v if s["hotkeys"] else "") for k, v in s["keys"].items()}

    # Spotify
    win = ctx.windows.np_open
    if not np.available:
        sp_sub = "Needs Windows 10 or newer"
    elif not np.tracking:
        sp_sub = "Tracking off (Settings)"
    else:
        line = np.song_line()
        snap = np.snapshot()
        sp_sub = (("Paused · " if snap["status"] == "paused" else "") + line) if line else "Now Playing window · no song yet"
    sp_state, sp_on = ("Window open" if win else "Closed"), win
    # OBS
    if obs_on:
        ob_sub, ob_state = "OBS Studio is open", "Running"
    elif obs.find_obs(s):
        ob_sub, ob_state = "Opens OBS Studio", "Closed"
    else:
        ob_sub, ob_state = "Set its location in Settings", "Not found"
    # Twitch
    if ch:
        tw_sub = (f"Stream Manager · {ch}" if s["twitch_target"] == "manager" else f"twitch.tv/{ch}") 
        tw_state = "Ready"
        chat_sub, chat_state = "Pop-out chat window", "Open" if ctx.windows.chat_open else "Closed"
    else:
        tw_sub, tw_state = "Set your channel in Settings", "No channel"
        chat_sub, chat_state = "Set your channel in Settings", "No channel"

    # Counters: the game in front (or last played), and its first shown counter
    cs = ctx.counters
    gid = cs.current_game()
    shown = [c for c in cs.list(gid) if c["show"]] if gid else []
    if gid and shown:
        co_sub = f'{cs.game_name(gid)} · {shown[0]["name"]} {shown[0]["run"]:,}'
    elif gid:
        co_sub = f"{cs.game_name(gid)} · no counters yet"
    else:
        co_sub = f'{len(cs.list())} counters · play a game to count'
    co_on = bool(gid) and ctx.keys.running
    co_state = "Counting" if co_on else ("Off" if not s["counters_on"] else "Waiting")
    # Aspirant's Record
    ar = ctx.aspirant
    if ar.connected:
        ar_sub, ar_state = ("Path of Exile 2 is running" if ar.game_running else "Ready for Path of Exile 2"), "Connected"
    elif ar.running:
        ar_sub, ar_state = "Starting…", "Starting"
    elif s["ar_path"]:
        ar_sub, ar_state = ("Starts with Path of Exile 2" if s["ar_autostart"] else "Click to open"), "Not running"
    else:
        ar_sub, ar_state = "Have it? Point to it in Settings", "Not found"

    tiles = "".join([
        _tile("spotify", icon(MUSIC), "Spotify", sp_sub, sp_state, sp_on, keys["spotify"]),
        _tile("obs", icon(REC), "OBS", ob_sub, ob_state, obs_on, keys["obs"]),
        _tile("twitch", icon(TV), "Twitch", tw_sub, tw_state, bool(ch), keys["twitch"]),
        _tile("chat", icon(CHAT), "Twitch Chat", chat_sub, chat_state, ctx.windows.chat_open, keys["chat"], quiet=True),
        _tile("counters", icon(TALLY), "Counters", co_sub, co_state, co_on, keys.get("add_counter", "") and f'{keys["add_counter"]} adds'),
        _tile("aspirant", icon(BOOK), "Aspirant's Record", ar_sub, ar_state, ar.connected, "", quiet=not ar.connected),
    ])
    show_set = " + ".join(TOOLS[t] for t in s["start_set"] if t in TOOLS) or "pick tools in Settings"

    u = ctx.updater
    upd = ""
    if u and u.status == "available":
        upd = f'<a class="lbtn on" onclick="emitEvent(\'update\')" title="Version {esc(u.latest)} is out. Click to update and restart.">Update</a>'
    elif u and u.status == "downloading":
        upd = '<span class="lbtn on">Updating…</span>'
    elif u and u.status == "error":
        upd = f'<a class="lbtn" onclick="emitEvent(\'update\')" title="{esc(u.error)}">Update failed</a>'

    lights = (f'<span class="light"><span class="dot {"on" if sp_on else "off"}"></span>Spotify</span>'
              f'<span class="light"><span class="dot {"on" if obs_on else "off"}"></span>OBS</span>'
              f'<span class="light"><span class="dot {"on" if ch else "off"}"></span>Twitch{"" if ch else " (no channel)"}</span>')
    toast = f'<div class="toast">{esc(ctx.toast_text())}</div>' if ctx.toast_text() else ""
    if ctx.port_note:
        lights += (f'<span class="light" style="color:var(--bad)" title="{esc(ctx.port_note)}">'
                   f'<span class="dot red"></span>OBS link on port {ctx.port}</span>')
    return (
        theme_style(s["theme"]) +
        '<div class="lnfit"><div class="ln">'
        '<div class="wbar wdrag"><span class="dot acc"></span><span class="name">Circus Entertainment Stream Gear</span>'
        '<span class="grab"></span>'
        f'<a class="wbtn" title="Minimize" onclick="emitEvent(\'min\')">{MIN}</a>'
        f'<a class="wbtn x" title="Close" onclick="emitEvent(\'close\')">{CLOSE}</a></div>'
        '<div class="head wdrag"><div class="gear">STREAM GEAR</div><div class="title">Circus Entertainment</div>'
        '<div class="tag">Everything for the stream, one click away.</div></div>'
        f'<div class="tiles">{tiles}</div>'
        '<div class="go"><a class="show" onclick="emitEvent(\'show\')"><span class="t">Start the show</span>'
        f'<span class="s">{esc(show_set)}</span></a>'
        + obs_link(ctx.overlay_url("strip"), 880, 110, "Now Playing - strip", "Copy Now Playing link", "tool") + '</div>'
        f'{toast}<div class="lfoot">{lights}<span style="flex:1"></span><span class="ver">v{__version__}</span>{upd}'
        '<a class="lbtn" onclick="emitEvent(\'settings\')">Settings</a></div></div></div>')


# ---------------------------------------------------------------- quick bar
def bar_page(ctx) -> None:
    root = _shell(ctx)
    _wire(ctx, "bar")
    ui.on("skip", lambda: ctx.np.skip())
    ui.on("launcher", lambda: ctx.windows.show_launcher())
    ui.on("pin", lambda: ctx.windows.set_bar_on_top(not ctx.settings["bar_on_top"]))

    def draw():
        root.set_content(render_bar(ctx))

    draw()
    ui.timer(1.0, draw)


def render_bar(ctx) -> str:
    s, np = ctx.settings, ctx.np
    line = np.song_line() if np.tracking else ""
    tip = "Close the Now Playing window" if ctx.windows.np_open else "Open the Now Playing window"
    song = (f'<a class="song" onclick="emitEvent(\'spotify\')" title="{tip}">{icon(MUSIC, 13)}<span>{esc(line)}</span></a>'
            if line else
            f'<a class="song idle" onclick="emitEvent(\'spotify\')" title="{tip}">{icon(MUSIC, 13)}<span>'
            f'{"No song yet" if np.tracking else "Song tracking off (Settings)"}</span></a>')
    air = (f'<span class="air"><span class="dot red"></span>Show {clock(time.time() - ctx.show_started)}</span>'
           if ctx.show_started else "")
    toast = ctx.toast_text()
    if toast:
        air = f'<span class="air" style="color:var(--text)">{esc(toast)}</span>'
    return (
        theme_style(s["theme"]) +
        '<div class="qb"><div class="top wdrag"><span class="brand">Circus Entertainment</span>' + air +
        '<span class="grab"></span>'
        f'<span class="pin{" on" if s["bar_on_top"] else ""}" onclick="emitEvent(\'pin\')" title="Keep this bar above other windows">Keep on top</span>'
        f'<a class="mini" title="Open the launcher" onclick="emitEvent(\'launcher\')">{FULL}</a>'
        f'<a class="mini" title="Minimize" onclick="emitEvent(\'min\')">{MIN}</a>'
        f'<a class="mini" title="Close" onclick="emitEvent(\'close\')">{CLOSE}</a></div>'
        f'<div class="row">{song}'
        f'<a class="b" title="Skip song" onclick="emitEvent(\'skip\')">{icon(SKIP, 12, width=1.8)}</a>'
        f'<a class="b{" on" if ctx.obs_running() else ""}" onclick="emitEvent(\'obs\')">{icon(REC, 13, width=1.8)}OBS</a>'
        f'<a class="b" onclick="emitEvent(\'twitch\')">{icon(TV, 13, width=1.8)}Twitch</a>'
        f'<a class="b{" on" if ctx.windows.chat_open else ""}" title="Pop-out chat" onclick="emitEvent(\'chat\')">{icon(CHAT, 13, width=1.8)}</a>'
        '</div></div>')


# ---------------------------------------------------------------- settings
def settings_page(ctx) -> None:
    ui.add_head_html(CSS + theme_style(ctx.settings["theme"]))
    ui.query("body").style("overflow:auto")
    s = ctx.settings
    with ui.column().classes("set w-full gap-0"):
        ui.html('<h1>Settings</h1>', sanitize=False)
        ui.html('<div class="sub">Saved on this PC only. Nothing here is shared or uploaded.</div>', sanitize=False)

        # Look
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Look</div>', sanitize=False)
            picker = ui.html("", sanitize=False)

            def draw_themes():
                cur = s["theme"] if s["theme"] in THEMES else "slate"
                cards = "".join(
                    f'<a class="sw{" on" if k == cur else ""}" onclick="emitEvent(\'theme\', \'{k}\')" title="Use {t["label"]}">'
                    '<span class="chips">' + "".join(f'<i style="background:{t[c]}"></i>' for c in ("bg", "tile", "border", "dim", "accent", "soft", "text"))
                    + f'</span><span class="nm">{t["label"]}<span>{t["hint"]}</span></span></a>'
                    for k, t in THEMES.items())
                picker.set_content(f'<div class="themes">{cards}</div>'
                                   '<div class="hint" style="margin-top:6px">Changes every window and the Now Playing overlay in OBS straight away.</div>')

            def pick(e):
                a = e.args[0] if isinstance(e.args, (list, tuple)) and e.args else e.args
                name = a if isinstance(a, str) else ""
                if name not in THEMES:
                    return
                ctx.set_theme(name)
                ui.run_javascript("(function(v){for(var k in v)document.documentElement.style.setProperty(k,v[k]);})("
                                  + __import__("json").dumps({f"--{k}": theme(name)[k] for k in KEYS}) + ")")
                draw_themes()

            ui.on("theme", pick)
            draw_themes()

        # Twitch
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Twitch</div>', sanitize=False)
            status = ui.html("", sanitize=False)

            def show_status():
                ch = s["twitch_channel"]
                status.set_content(f'<div class="hint ok">Opens twitch.tv/{esc(ch)}</div>' if ch
                                   else '<div class="hint bad">No channel yet: the Twitch buttons will ask for one.</div>')

            def set_channel(e):
                ch = twitch.clean_channel(e.value)
                if ch or not e.value.strip():
                    s["twitch_channel"] = ch
                show_status()

            ui.input("Your channel", value=s["twitch_channel"], placeholder="name or twitch.tv link",
                     on_change=set_channel).props("outlined dense dark color=primary").classes("w-full")
            show_status()
            ui.radio({"channel": "Twitch button opens my channel page", "manager": "Twitch button opens Stream Manager"},
                     value=s["twitch_target"], on_change=lambda e: s.__setitem__("twitch_target", e.value)).props("dark dense color=primary")
            ui.switch("Keep the pop-out chat above other windows", value=s["chat_on_top"],
                      on_change=lambda e: s.__setitem__("chat_on_top", e.value)).props("dark dense color=primary")

        # OBS
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">OBS</div>', sanitize=False)
            found = ui.html("", sanitize=False)

            def show_found():
                p = obs.find_obs(s)
                found.set_content(f'<div class="hint ok">Using {esc(p)}</div>' if p
                                  else '<div class="hint bad">OBS not found. Paste the path to obs64.exe (or its folder).</div>')

            def set_path(e):
                s["obs_path"] = e.value.strip().strip('"')
                show_found()

            ui.input("obs64.exe location (leave empty to find it automatically)", value=s["obs_path"],
                     on_change=set_path).props("outlined dense dark color=primary").classes("w-full")
            show_found()

        # Spotify
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Spotify · Now Playing</div>', sanitize=False)
            ui.switch("Track what's playing", value=s["spotify_tracking"],
                      on_change=lambda e: ctx.np.set_tracking(e.value)).props("dark dense color=primary")
            ui.switch("Only follow the Spotify app (off: whatever Windows says is playing)", value=bool(s["spotify_app"]),
                      on_change=lambda e: s.__setitem__("spotify_app", "spotify" if e.value else "")).props("dark dense color=primary")
            ui.html('<div class="hint" style="margin-top:8px"><b>On stream (best):</b> click one to copy its link. In OBS: <b>+</b> → '
                    '<b>Browser</b> → paste it as the URL and use the size on the button. It\'s see-through, in your chosen theme.</div>'
                    '<div class="olinks">'
                    + obs_link(ctx.overlay_url("card"), 440, 150, "Now Playing - card", "Card", "olink")
                    + obs_link(ctx.overlay_url("strip"), 880, 110, "Now Playing - strip", "Wide strip", "olink")
                    + '</div><div class="hint"><b>Sharpest:</b> don\'t resize it with the red handles. Set the size you want in the '
                    'source\'s Properties (Width × Height, e.g. strip 640 × 80, card 330 × 112) and the text is drawn at that exact size, '
                    'so OBS never stretches or shrinks it. Right-click → Transform → Reset Transform after changing it. '
                    'Add <code>&amp;bg=none</code> for no backing plate, '
                    '<code>&amp;hidepaused=1</code> to hide while paused.</div>', sanitize=False)
            wire_copy(lambda t: ui.notify(t, position="bottom", timeout=5000))
            ui.html('<div class="hint" style="margin-top:8px"><b>Or the Now Playing window</b> (Spotify tile) with OBS '
                    '<b>Window Capture</b>: pick "[CircusStreamGear.exe]: Now Playing - Stream Gear". Keep it open, not minimized.</div>',
                    sanitize=False)
            layout = {"box": "card", "long": "strip"}.get(s["np_layout"], s["np_layout"])
            ui.radio({"auto": "Window: strip when wide, card when not", "card": "Window: always the card", "strip": "Window: always the strip"},
                     value=layout, on_change=lambda e: ctx.windows.set_np_layout(e.value)).props("dark dense color=primary")
            ui.switch("Keep the Now Playing window above other windows", value=s["np_on_top"],
                      on_change=lambda e: ctx.windows.set_np_on_top(e.value)).props("dark dense color=primary")

        # Start the show
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Start the show opens</div>', sanitize=False)
            row = ui.row().classes("gap-4")
            for key, name in (("spotify", "Now Playing window"), ("obs", "OBS"), ("twitch", "Twitch"), ("chat", "Twitch Chat")):
                def toggle(e, key=key):
                    cur = [t for t in s["start_set"] if t != key]
                    if e.value:
                        cur.append(key)
                    s["start_set"] = [t for t in ("spotify", "obs", "twitch", "chat") if t in cur]
                with row:
                    ui.checkbox(name, value=key in s["start_set"], on_change=toggle).props("dark dense color=primary")

        # Hotkeys
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Hotkeys</div>', sanitize=False)
            ui.html('<div class="hint">They work while a game is in front. Type one like <code>Ctrl+Alt+N</code>; it needs Ctrl, Alt '
                    'or Win so it can\'t take a key your game needs. If a game already uses one, change it here. '
                    'Clear a box to turn that hotkey off.</div>', sanitize=False)
            ui.switch("Use hotkeys", value=s["hotkeys"],
                      on_change=lambda e: (s.__setitem__("hotkeys", e.value), ctx.hotkeys_changed())).props("dark dense color=primary")
            warn = ui.html("", sanitize=False)

            def show_failed():
                bad = ctx.hotkeys.failed if ctx.hotkeys else []
                warn.set_content(f'<div class="hint bad">Another program already uses: {esc(", ".join(bad))}. '
                                 'Pick a different one.</div>' if bad else "")

            grid = ui.grid(columns=2).classes("w-full gap-x-3 gap-y-1")
            for key, name in (("spotify", "Now Playing window"), ("obs", "OBS"), ("twitch", "Twitch"),
                              ("chat", "Twitch Chat"), ("add_counter", "New counter (over your game)")):
                def save(e, key=key):
                    text = (e.sender.value or "").strip()
                    tidy = format_hotkey(text)
                    if text and not tidy:
                        ui.notify(f'"{text}" isn\'t a hotkey I can use. Try something like Ctrl+Alt+N.', type="warning")
                        e.sender.value = s["keys"].get(key, "")
                        return
                    e.sender.value = tidy
                    keys = dict(s["keys"]); keys[key] = tidy
                    s["keys"] = keys
                    ctx.hotkeys_changed()
                    ui.timer(0.6, show_failed, once=True)
                with grid:
                    ui.input(name, value=s["keys"].get(key, "")).props("dark dense outlined").classes("w-full").on("blur", save)
            show_failed()

        # Aspirant's Record
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Aspirant\'s Record</div>', sanitize=False)
            ar_status = ui.html("", sanitize=False)
            ui.timer(1.0, lambda: ar_status.set_content(
                f'<div class="hint">Status: <b>{esc(ctx.aspirant.status())}</b>. It\'s found by itself the first time it runs; '
                'or paste where AspirantsRecord.exe is.</div>'))
            ui.input("AspirantsRecord.exe location", value=s["ar_path"],
                     on_change=lambda e: s.__setitem__("ar_path", (e.value or "").strip().strip('"'))) \
                .props("dark dense outlined clearable").classes("w-full")
            ui.switch("Start it hidden (no window, just the tray) when Path of Exile 2 opens", value=s["ar_autostart"],
                      on_change=lambda e: s.__setitem__("ar_autostart", e.value)).props("dark dense color=primary")

        # Counters
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">Counters</div>', sanitize=False)
            ui.switch("Count keys for the counters while their game is in front. Only the keys you pick are "
                      "looked at; nothing is recorded. Takes effect after a restart.", value=s["counters_on"],
                      on_change=lambda e: s.__setitem__("counters_on", e.value)).props("dark dense color=primary")
            ui.switch("Read my Twitch chat for counter commands like !tink (anonymous, read-only, nothing to sign up for)",
                      value=s["chat_commands"],
                      on_change=lambda e: (s.__setitem__("chat_commands", e.value), ctx.chat_reader.restart())) \
                .props("dark dense color=primary")
            ui.button("Open counters", on_click=lambda: ctx.windows.open_counters()).props("flat dense color=primary")

        # App
        with ui.column().classes("sec w-full gap-1"):
            ui.html('<div class="st">App</div>', sanitize=False)
            ui.switch("Close to the tray: closing the launcher keeps Stream Gear running by the clock, so overlays keep "
                      "working. Quit from the tray icon. Takes effect after a restart.", value=s["tray"],
                      on_change=lambda e: s.__setitem__("tray", e.value)).props("dark dense color=primary")
            def start_menu(e):
                from ..shortcut import sync
                s["start_menu"] = e.value
                sync(s)
            ui.switch('Start menu shortcut "Stream Gear", so Windows Search finds it', value=s["start_menu"],
                      on_change=start_menu).props("dark dense color=primary")
            ui.switch("Keep the quick bar above other windows", value=s["bar_on_top"],
                      on_change=lambda e: ctx.windows.set_bar_on_top(e.value)).props("dark dense color=primary")
            ui.switch("Check GitHub for updates", value=s["check_updates"],
                      on_change=lambda e: s.__setitem__("check_updates", e.value)).props("dark dense color=primary")
            ui.button("Open settings folder", on_click=ctx.open_data_folder).props("flat dense color=primary")
