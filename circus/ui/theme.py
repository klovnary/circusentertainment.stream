"""Shared look: muted, tonal colour themes (Slate, Sage, Clay) on Inter. Colours are CSS variables, so a theme
change shows straight away."""
from __future__ import annotations

from html import escape

THEMES = {
    # Muted, tonal palettes: each colour is a quieter or lighter step of its neighbour.
    "slate": {"label": "Slate", "hint": "cool blue-greys",
              "bg": "#16191d", "panel": "#1b1f24", "tile": "#20252b", "line": "#2a3038", "border": "#353d47",
              "dim": "#6c7580", "muted": "#99a3ae", "accent": "#8ea2b6", "soft": "#a7b4c2", "text": "#e2e6eb",
              "good": "#8fb09c", "bad": "#c48f8f"},
    "sage": {"label": "Sage", "hint": "soft green-greys",
             "bg": "#161a17", "panel": "#1b201c", "tile": "#212722", "line": "#2b332d", "border": "#36403a",
             "dim": "#6c766d", "muted": "#9ca69c", "accent": "#94aa95", "soft": "#b3c0a9", "text": "#e4e8e2",
             "good": "#a6c29b", "bad": "#c4978b"},
    "clay": {"label": "Clay", "hint": "warm taupe",
             "bg": "#1a1716", "panel": "#1f1b1a", "tile": "#25201e", "line": "#312a27", "border": "#3d3532",
             "dim": "#776d66", "muted": "#a69b93", "accent": "#b39a89", "soft": "#c7b3a1", "text": "#ebe5e0",
             "good": "#a5b391", "bad": "#c98f82"},
}
DEFAULT_THEME = "slate"
KEYS = ("bg", "panel", "tile", "line", "border", "dim", "muted", "accent", "soft", "text", "good", "bad")


def theme(name: str | None) -> dict:
    return THEMES.get(name or "", THEMES[DEFAULT_THEME])


def theme_vars(name: str | None) -> dict:
    t = theme(name)
    return {f"--{k}": t[k] for k in KEYS}


def theme_style(name: str | None) -> str:
    """A <style> block setting the colour variables; re-sent with every redraw, so a change shows at once."""
    body = ";".join(f"{k}:{v}" for k, v in theme_vars(name).items())
    return f"<style>:root{{{body}}}</style>"


CSS = r"""
<style>
@font-face { font-family: 'Inter'; src: url('/fonts/InterVariable.woff2') format('woff2'); font-weight: 100 900; font-display: block; }
:root { --bg:#16191d; --panel:#1b1f24; --tile:#20252b; --line:#2a3038; --border:#353d47; --dim:#6c7580; --muted:#99a3ae;
        --accent:#8ea2b6; --soft:#a7b4c2; --text:#e2e6eb; --good:#8fb09c; --bad:#c48f8f; }
html, body { margin: 0; height: 100%; background: var(--bg); overflow: hidden; scrollbar-width: none; transition: background .2s; }
::-webkit-scrollbar { display: none; }
.nicegui-content { padding: 0 !important; }
body, .q-field, .q-checkbox, .q-radio, .q-toggle, .q-btn { font-family: 'Inter', 'Segoe UI', sans-serif; }
a { color: inherit; text-decoration: none; cursor: pointer; }
.dot { display: inline-block; width: 6px; height: 6px; border-radius: 3px; box-sizing: border-box; flex-shrink: 0; }
.dot.on { background: var(--good); } .dot.off { border: 1px solid var(--dim); } .dot.red { background: var(--bad); }
.dot.acc { background: var(--accent); }

/* ---------------- launcher: a fixed 640x520 stage, scaled to the window (Windows display scaling safe) */
.lnfit { position: fixed; inset: 0; background: var(--bg); overflow: hidden; }
.ln { position: absolute; left: 50%; top: 50%; width: 640px; height: 520px; overflow: hidden; box-sizing: border-box;
      transform: translate(-50%, -50%) scale(var(--s, 1)); transform-origin: 50% 50%;
      background: var(--bg); border: 1px solid var(--line); color: var(--text);
      font-family: 'Inter', 'Segoe UI', sans-serif; user-select: none; }
.wbar { position: absolute; left: 0; right: 0; top: 0; height: 30px; display: flex; align-items: center; gap: 8px; padding-left: 12px;
        background: var(--panel); border-bottom: 1px solid var(--line); z-index: 5; }
.wbar .name { font-size: 11.5px; font-weight: 500; color: var(--muted); white-space: nowrap; }
.wbar .grab { flex: 1; align-self: stretch; }
.wbtn { width: 42px; height: 30px; display: flex; align-items: center; justify-content: center; color: var(--muted); cursor: pointer; }
.wbtn:hover { color: var(--text); background: var(--tile); } .wbtn.x:hover { background: var(--bad); color: var(--bg); }
.ln .head { position: absolute; left: 36px; right: 36px; top: 52px; }
.ln .gear { font-size: 11px; font-weight: 600; letter-spacing: 3px; color: var(--accent); }
.ln .title { font-size: 26px; font-weight: 600; letter-spacing: -.3px; color: var(--text); margin-top: 4px; line-height: 1.15; }
.ln .tag { font-size: 13.5px; color: var(--muted); margin-top: 6px; }
.tiles { position: absolute; left: 36px; right: 36px; top: 152px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; }
.tile { box-sizing: border-box; min-width: 0; height: 72px; display: flex; align-items: center; gap: 12px; padding: 0 12px; cursor: pointer;
        border-radius: 8px; background: var(--tile); border: 1px solid var(--line); transition: border-color .15s, background .15s; }
.tile:hover { border-color: var(--border); background: var(--panel); }
.tile .ic { width: 36px; height: 36px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 8px;
            background: var(--panel); border: 1px solid var(--line); color: var(--accent); }
.tile .tx { flex: 1; min-width: 0; }
.tile .n { display: block; font-size: 14.5px; font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tile .s { display: block; font-size: 12.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px; }
.tile .st { display: flex; flex-direction: column; align-items: flex-end; gap: 5px; flex-shrink: 0; }
.tile .state { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; color: var(--muted); }
.tile .key { font-size: 10px; color: var(--dim); }
.go { position: absolute; left: 36px; right: 36px; top: 412px; display: flex; gap: 10px; }
.show { flex: 1; height: 42px; box-sizing: border-box; display: flex; align-items: center; justify-content: center; gap: 10px; cursor: pointer;
        border-radius: 8px; border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent);
        background: color-mix(in srgb, var(--accent) 15%, transparent); transition: background .15s; }
.show:hover { background: color-mix(in srgb, var(--accent) 24%, transparent); }
.show .t { font-size: 14.5px; font-weight: 600; color: var(--text); }
.show .s { font-size: 12.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tile .n .badge { font-size: 10px; font-weight: 600; letter-spacing: .5px; color: var(--accent); margin-left: 6px; }
.tool { height: 42px; box-sizing: border-box; display: flex; align-items: center; padding: 0 14px; border-radius: 8px; border: 1px solid var(--line);
        background: var(--tile); font-size: 12.5px; font-weight: 500; color: var(--text); cursor: pointer; white-space: nowrap; }
.tool:hover { border-color: var(--border); background: var(--panel); }
.olinks { display: flex; gap: 8px; margin: 6px 0 4px; }
.olink { display: inline-flex; align-items: center; height: 30px; padding: 0 14px; border-radius: 6px; border: 1px solid var(--border); background: var(--tile);
         font-size: 12.5px; font-weight: 500; color: var(--text); }
.olink:hover { border-color: var(--accent); }
.olink .sz, .tool .sz { margin-left: 8px; font-size: 11px; color: var(--muted); font-weight: 400; }
.lfoot { position: absolute; left: 0; right: 0; bottom: 0; height: 36px; background: var(--panel); border-top: 1px solid var(--line);
         display: flex; align-items: center; gap: 14px; padding: 0 10px 0 14px; font-size: 11px; color: var(--muted); white-space: nowrap; }
.lfoot .light { display: inline-flex; align-items: center; gap: 5px; }
.lfoot .ver { color: var(--muted); font-size: 10.5px; }
.lbtn { height: 24px; box-sizing: border-box; display: flex; align-items: center; padding: 0 12px; border-radius: 6px; border: 1px solid var(--line);
        background: var(--tile); font-size: 12px; font-weight: 500; color: var(--text); cursor: pointer; }
.lbtn:hover { border-color: var(--border); }
.lbtn.on { border-color: color-mix(in srgb, var(--accent) 55%, transparent); background: color-mix(in srgb, var(--accent) 15%, transparent); }
.toast { position: absolute; left: 50%; bottom: 46px; transform: translateX(-50%); padding: 6px 12px; border-radius: 6px; background: var(--panel);
         border: 1px solid var(--border); color: var(--text); font-size: 12px; white-space: nowrap; z-index: 6; }

/* ---------------- quick bar: 480x64 design, zoomed to fill the 540x72 window */
.qb { zoom: var(--z, 1.125); width: 480px; height: 64px; box-sizing: border-box; background: var(--bg); border: 1px solid var(--line);
      display: flex; flex-direction: column; font-family: 'Inter', 'Segoe UI', sans-serif; font-size: 12px; color: var(--text);
      overflow: hidden; user-select: none; }
.qb .top { height: 22px; flex-shrink: 0; display: flex; align-items: center; gap: 6px; padding: 0 6px 0 8px; border-bottom: 1px solid var(--line);
           background: var(--panel); }
.qb .top .brand { font-weight: 600; font-size: 10.5px; color: var(--muted); }
.qb .top .air { display: inline-flex; align-items: center; gap: 4px; font-size: 10px; color: var(--muted); }
.qb .top .grab { flex: 1; align-self: stretch; }
.qb .top .pin { font-size: 10px; color: var(--dim); cursor: pointer; margin-right: 2px; } .qb .top .pin.on { color: var(--accent); }
.qb .mini { width: 18px; height: 16px; display: inline-flex; align-items: center; justify-content: center; border-radius: 3px;
            color: var(--muted); cursor: pointer; }
.qb .mini:hover { background: var(--tile); color: var(--text); }
.qb .row { flex: 1; display: flex; align-items: stretch; gap: 4px; padding: 4px; }
.qb .song { flex: 1; min-width: 0; display: flex; align-items: center; gap: 6px; padding: 0 8px; border-radius: 5px; color: var(--accent);
            border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent); background: color-mix(in srgb, var(--accent) 12%, transparent); }
.qb .song.idle { border-color: var(--line); background: var(--tile); color: var(--dim); }
.qb .song span { font-size: 12.5px; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.qb .song.idle span { color: var(--muted); }
.qb .b { display: flex; align-items: center; justify-content: center; gap: 5px; padding: 0 8px; border-radius: 5px; border: 1px solid var(--line);
         background: var(--tile); color: var(--muted); font-size: 11px; cursor: pointer; }
.qb .b:hover { border-color: var(--border); color: var(--text); }
.qb .b.on { border-color: color-mix(in srgb, var(--accent) 45%, transparent); color: var(--text); }
.qb .b svg { color: var(--accent); }

/* ---------------- settings window */
.set { color: var(--text); font-family: 'Inter', 'Segoe UI', sans-serif; font-size: 13px; padding: 16px 18px; }
.set h1 { font-weight: 600; font-size: 20px; line-height: 1.3; margin: 0; color: var(--text); }
.set .sub { color: var(--muted); margin-bottom: 2px; }
.set .sec { border: 1px solid var(--line); border-radius: 8px; background: var(--panel); padding: 10px 12px 10px; margin-top: 14px; box-sizing: border-box; }
.set .st { font-size: 11px; font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: var(--accent); }
.set .hint { color: var(--muted); font-size: 11.5px; line-height: 1.45; }
.set .hint b, .set .hint code { color: var(--text); font-weight: 600; }
.set .ok { color: var(--good); } .set .bad { color: var(--bad); }
.set .q-field__control, .set .q-field__native, .set .q-field__label { color: var(--text) !important; }
.set .q-field--outlined .q-field__control:before { border-color: var(--border) !important; }
.set .q-checkbox__label, .set .q-radio__label, .set .q-toggle__label { color: var(--text); }
html body { --q-primary: var(--accent) !important; }
.text-primary { color: var(--accent) !important; } .bg-primary { background: var(--accent) !important; }
.q-toggle__inner--falsy .q-toggle__thumb:after { background: var(--muted) !important; }
.q-toggle__track { background: var(--border) !important; opacity: 1 !important; }
.q-toggle__inner--truthy .q-toggle__track { background: color-mix(in srgb, var(--accent) 45%, var(--tile)) !important; }
.q-toggle__inner--truthy .q-toggle__thumb:after { background: var(--soft) !important; }
.q-radio__inner, .q-checkbox__inner { color: var(--dim); }
.q-radio__inner--truthy, .q-checkbox__inner--truthy { color: var(--accent) !important; }
.q-checkbox__inner--truthy .q-checkbox__bg { background: var(--accent) !important; border-color: var(--accent) !important; }
.q-checkbox__svg { color: var(--bg) !important; }
.q-field--focused .q-field__control:after { border-color: var(--accent) !important; }
.q-notification { background: var(--panel) !important; color: var(--text) !important; border: 1px solid var(--border); }
.themes { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.sw { width: 150px; box-sizing: border-box; padding: 8px; border-radius: 8px; border: 1px solid var(--line); background: var(--tile); cursor: pointer; }
.sw:hover { border-color: var(--border); } .sw.on { border-color: var(--accent); }
.sw .chips { display: flex; height: 18px; border-radius: 4px; overflow: hidden; }
.sw .chips i { flex: 1; }
.sw .nm { display: flex; align-items: baseline; gap: 6px; margin-top: 6px; font-size: 12.5px; font-weight: 600; color: var(--text); }
.sw .nm span { font-size: 11px; font-weight: 400; color: var(--muted); }
</style>
"""

FIT_JS = """<script>
(function () {
  function fit() {
    var s = Math.min(window.innerWidth / 640, window.innerHeight / 520);
    document.documentElement.style.setProperty('--s', Math.max(0.5, s).toFixed(4));
    var z = Math.min(window.innerWidth / 480, window.innerHeight / 64);
    document.documentElement.style.setProperty('--z', Math.max(0.6, z).toFixed(4));
  }
  window.addEventListener('resize', fit); window.addEventListener('load', fit); fit();
  /* Title-bar drag: hand it to Windows (smooth, no drift). Buttons inside the bar still click. */
  document.addEventListener('mousedown', function (e) {
    if (e.button !== 0 || !e.target.closest('.wdrag') || e.target.closest('a, button, .pin')) return;
    var api = window.pywebview && window.pywebview.api;
    if (!api || !api.start_drag) return;
    e.preventDefault();
    var offX = e.clientX, offY = e.clientY;
    api.start_drag().then(function (ok) {
      if (ok) return;
      /* Fallback if Windows' drag isn't available: follow the mouse ourselves. */
      function mv(ev) { api.move(ev.screenX - offX, ev.screenY - offY); }
      function up() { window.removeEventListener('mousemove', mv); window.removeEventListener('mouseup', up); }
      window.addEventListener('mousemove', mv); window.addEventListener('mouseup', up);
    });
  });
})();
</script>"""


def esc(text) -> str:
    return escape(str(text or ""), quote=True)


def clock(seconds: float) -> str:
    s = int(max(0, seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}"


def icon(paths: str, size: int = 19, color: str = "currentColor", width: float = 1.6) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


MUSIC = '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>'
REC = '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/>'
TV = '<rect x="3" y="5" width="18" height="12" rx="1"/><path d="M8 21h8M12 17v4"/><path d="M10 9l4 2-4 2z"/>'
CHAT = '<path d="M4 5h16v10H9l-5 4z"/><path d="M8 9h8M8 12h5"/>'
SKIP = '<path d="M5 5l9 7-9 7z"/><path d="M18 5v14"/>'
MIN = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 5.5h8" stroke="currentColor" stroke-width="1.3"/></svg>'
CLOSE = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1.5 1.5l7 7M8.5 1.5l-7 7" stroke="currentColor" stroke-width="1.3"/></svg>'
FULL = '<svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="2.5" width="8" height="7" fill="none" stroke="currentColor" stroke-width="1.3"/></svg>'

TALLY = '<path d="M5 5v14M9 5v14M13 5v14M17 5v14"/><path d="M3 15L19 9"/>'
BOOK = '<path d="M5 4h10a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h10"/><path d="M9 8h5"/>'

