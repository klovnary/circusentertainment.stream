"""Shared look: dark bronze frame, gold Cinzel titles, italic Cormorant subtitles (matches the design)."""
from __future__ import annotations

from html import escape

CSS = r"""
<style>
@font-face { font-family: 'Cinzel'; src: url('/fonts/Cinzel.ttf') format('truetype'); font-weight: 400 900; }
@font-face { font-family: 'Cormorant'; src: url('/fonts/CormorantGaramond-Italic.ttf') format('truetype'); font-style: italic; font-weight: 300 700; }
:root { --bg:#0c0a08; --panel:#120d08; --line:#3a2c1a; --border:#4a3820; --bronze:#8a6431; --live:#d9a35a;
        --hi:#eed490; --text:#e8dcc0; --grey:#a89a80; --dim:#7a6e5a; --pos:#8fcc7a; --neg:#e07a64; }
html, body { margin: 0; height: 100%; background: var(--bg); overflow: hidden; scrollbar-width: none; }
::-webkit-scrollbar { display: none; }
.nicegui-content { padding: 0 !important; }
.cin { font-family: 'Cinzel', serif; }
.lore { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 500; }
.gold { background: linear-gradient(180deg, #fff4da, #ecd29a 48%, #b98a45); -webkit-background-clip: text; background-clip: text; color: transparent; }
a { color: inherit; text-decoration: none; cursor: pointer; }
.dot { display: inline-block; width: 7px; height: 7px; border-radius: 4px; box-sizing: border-box; }
.dot.on { background: var(--pos); } .dot.off { border: 1px solid var(--dim); } .dot.red { background: var(--neg); }
.dot.amber { background: var(--live); }

/* ---------------- launcher: a fixed 640x440 stage, scaled to the window (Windows display scaling safe) */
.lnfit { position: fixed; inset: 0; background: var(--bg); overflow: hidden; }
.ln { position: absolute; left: 50%; top: 50%; width: 640px; height: 440px; overflow: hidden; box-sizing: border-box;
      transform: translate(-50%, -50%) scale(var(--s, 1)); transform-origin: 50% 50%;
      background: var(--bg); border: 1px solid var(--bronze); box-shadow: inset 0 0 0 1px #2a1f12;
      color: #c8c8c8; font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; user-select: none; }
.ln .tent { position: absolute; inset: 0; background: repeating-conic-gradient(from 0deg at 50% -40%, #1a130b 0deg 6deg, #110c07 6deg 12deg); }
.ln .shade { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 18%, rgba(160,60,35,.22), rgba(7,6,5,0) 45%),
             radial-gradient(ellipse at 50% 30%, rgba(7,6,5,.15), rgba(7,6,5,.92) 72%); }
.wbar { position: absolute; left: 0; right: 0; top: 0; height: 28px; display: flex; align-items: center; gap: 8px; padding-left: 10px;
        background: linear-gradient(180deg, rgba(23,17,11,.96), rgba(14,11,8,.9)); border-bottom: 1px solid var(--bronze);
        box-shadow: inset 0 -1px 0 #2a1f12; z-index: 5; }
.wbar .name { font-family: 'Cinzel', serif; font-size: 11px; letter-spacing: 1.5px; color: #a08a5c; white-space: nowrap; }
.wbar .grab { flex: 1; align-self: stretch; }
.wbtn { width: 40px; height: 28px; display: flex; align-items: center; justify-content: center; color: var(--grey);
        border-left: 1px solid #2a1f12; cursor: pointer; }
.wbtn:hover { color: var(--hi); background: rgba(217,163,90,.10); } .wbtn.x:hover { background: rgba(224,122,100,.25); color: #fff; }
.ln .head { position: absolute; left: 0; right: 0; top: 44px; text-align: center; }
.ln .title { display: inline-block; font-family: 'Cinzel', serif; font-weight: 600; font-size: 30px; line-height: 1.1; letter-spacing: 3px;
             filter: drop-shadow(0 2px 3px rgba(0,0,0,.9)) drop-shadow(0 0 14px rgba(217,163,90,.25)); }
.ln .gear { font-family: 'Cinzel', serif; font-weight: 600; font-size: 11px; letter-spacing: 6px; color: #c49a55; margin-top: 4px; }
.ln .rule { width: 240px; height: 1px; margin: 8px auto; background: linear-gradient(to right, rgba(138,100,49,0), #a07a40 50%, rgba(138,100,49,0)); }
.ln .tag { font-size: 19px; line-height: 1.3; color: #ddd5c6; text-shadow: 0 1px 3px #000; }
.tiles { position: absolute; left: 36px; right: 36px; top: 154px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; }
.tile { box-sizing: border-box; min-width: 0; height: 74px; display: flex; align-items: center; gap: 12px; padding: 0 12px; cursor: pointer;
        background: linear-gradient(180deg, rgba(34,25,15,.94), rgba(14,11,8,.94)); border: 1px solid #9a7438;
        box-shadow: inset 0 1px 0 rgba(255,225,170,.08), 0 4px 14px rgba(0,0,0,.7); transition: border-color .15s; }
.tile:hover { border-color: var(--live); } .tile.quiet { border-color: #6b4d26; }
.tile .ic { width: 38px; height: 38px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border: 1px solid #6b4d26; background: var(--bg); }
.tile .tx { flex: 1; min-width: 0; }
.tile .n { display: block; font-family: 'Cinzel', serif; font-size: 16px; color: #f5e9cc; text-shadow: 0 1px 2px #000; }
.tile .s { display: block; font-size: 14.5px; color: #cbbfa8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tile .st { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex-shrink: 0; }
.tile .state { display: inline-flex; align-items: center; gap: 5px; font-size: 11px; color: var(--grey); }
.tile .state.on { color: var(--pos); }
.tile .key { font-size: 10px; color: var(--dim); border: 1px solid var(--line); padding: 0 4px; }
.go { position: absolute; left: 36px; right: 36px; top: 332px; display: flex; gap: 10px; }
.show { flex: 1; height: 40px; box-sizing: border-box; display: flex; align-items: center; justify-content: center; gap: 10px; cursor: pointer;
        border: 1px solid var(--live); background: linear-gradient(180deg, #3a2a16, #1d160e);
        box-shadow: inset 0 1px 0 rgba(255,225,170,.12), 0 4px 14px rgba(0,0,0,.7); }
.show:hover { background: linear-gradient(180deg, #4a3519, #241a0f); }
.show .t { font-family: 'Cinzel', serif; font-weight: 700; font-size: 15px; letter-spacing: 1.5px; color: #f5e9cc; }
.show .s { font-size: 14px; color: #cbbfa8; }
.show .rec { width: 8px; height: 8px; border-radius: 4px; background: var(--neg); box-shadow: 0 0 8px rgba(224,122,100,.8); }
.tool { height: 40px; box-sizing: border-box; display: flex; align-items: center; padding: 0 12px; border: 1px solid #6b4d26; background: var(--bg);
        font-family: 'Cinzel', serif; font-size: 12.5px; color: #a9a9a9; cursor: pointer; white-space: nowrap; }
.tool:hover { color: #efe3c8; border-color: var(--bronze); }
.drag { cursor: grab; } .drag:active { cursor: grabbing; }
.olinks { display: flex; gap: 8px; margin: 6px 0 4px; }
.olink { display: inline-flex; align-items: center; height: 30px; padding: 0 14px; border: 1px solid var(--bronze); background: linear-gradient(#2a2016, #15110c);
         font-family: 'Cinzel', serif; font-size: 13px; color: #d9c48a; }
.olink:hover { border-color: var(--live); color: #efe3c8; }
.lfoot { position: absolute; left: 0; right: 0; bottom: 0; height: 34px; background: var(--panel); border-top: 1px solid var(--bronze);
         box-shadow: inset 0 1px 0 #2e2416; display: flex; align-items: center; gap: 12px; padding: 0 10px 0 14px; font-size: 11px; color: var(--grey); white-space: nowrap; }
.lfoot .light { display: inline-flex; align-items: center; gap: 5px; }
.lfoot .ver { color: #5f5446; font-size: 10px; }
.lbtn { height: 22px; box-sizing: border-box; display: flex; align-items: center; padding: 0 12px; border: 1px solid var(--bronze);
        box-shadow: inset 0 0 0 1px #2a1f12, inset 0 1px 0 #4a3a24; background: linear-gradient(#2a2016, #15110c);
        font-family: 'Cinzel', serif; font-size: 13px; color: #d9c48a; cursor: pointer; }
.lbtn:hover, .lbtn.on { border-color: var(--live); color: #efe3c8; }
.toast { position: absolute; left: 50%; bottom: 44px; transform: translateX(-50%); padding: 6px 12px; background: rgba(12,10,8,.97);
         border: 1px solid var(--bronze); color: var(--hi); font-size: 12px; white-space: nowrap; z-index: 6; }

/* ---------------- quick bar: 480x64 design, zoomed to fill the 540x72 window */
.qb { zoom: var(--z, 1.125); width: 480px; height: 64px; box-sizing: border-box; background: var(--bg); border: 1px solid var(--border);
      display: flex; flex-direction: column; font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 12px; color: var(--text);
      overflow: hidden; user-select: none; }
.qb .top { height: 22px; flex-shrink: 0; display: flex; align-items: center; gap: 6px; padding: 0 6px 0 8px; border-bottom: 1px solid var(--bronze);
           background: linear-gradient(180deg, #17110b, #0e0b08); }
.qb .top .brand { font-family: 'Cinzel', serif; font-weight: 700; font-size: 11px; letter-spacing: 1px; }
.qb .top .air { display: inline-flex; align-items: center; gap: 4px; font-size: 10px; color: var(--neg); }
.qb .top .grab { flex: 1; align-self: stretch; }
.qb .top .pin { font-size: 10px; color: var(--dim); cursor: pointer; margin-right: 2px; } .qb .top .pin.on { color: var(--hi); }
.qb .mini { width: 18px; height: 16px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--line);
            background: #15110c; color: #c8baa0; cursor: pointer; }
.qb .mini:hover { border-color: var(--bronze); color: var(--hi); }
.qb .row { flex: 1; display: flex; align-items: stretch; gap: 4px; padding: 4px; }
.qb .song { flex: 1; min-width: 0; display: flex; align-items: center; gap: 6px; padding: 0 8px; border: 1px solid var(--live); background: rgba(217,163,90,.12); }
.qb .song.idle { border-color: var(--line); background: #15110c; }
.qb .song span { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-size: 14px; color: #e2d6be; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.qb .b { display: flex; align-items: center; justify-content: center; gap: 5px; padding: 0 8px; border: 1px solid var(--line); background: #15110c;
         color: #c8baa0; font-size: 11px; cursor: pointer; }
.qb .b:hover { border-color: var(--bronze); color: var(--hi); } .qb .b.on { border-color: var(--live); color: var(--hi); }

/* ---------------- settings window */
.set { color: var(--text); font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; font-size: 13px; padding: 16px 18px; }
.set h1 { font-family: 'Cinzel', serif; font-weight: 600; font-size: 20px; letter-spacing: 2px; margin: 0; }
.set .sub { color: var(--grey); margin-bottom: 2px; }
.set .sec { border: 1px solid var(--border); background: #110d09; padding: 10px 12px 10px; margin-top: 14px; box-sizing: border-box; }
.set .st { font-family: 'Cinzel', serif; font-weight: 600; font-size: 13px; letter-spacing: .5px; color: var(--live); }
.set .hint { color: var(--dim); font-size: 11.5px; line-height: 1.4; }
.set .ok { color: var(--pos); } .set .bad { color: var(--neg); }
.set .q-field__control, .set .q-field__native { color: var(--text) !important; }
.set .q-field--outlined .q-field__control:before { border-color: var(--line) !important; }
.set .q-btn { font-family: 'Cinzel', serif; letter-spacing: .5px; }
</style>
"""

FIT_JS = """<script>
(function () {
  function fit() {
    var s = Math.min(window.innerWidth / 640, window.innerHeight / 440);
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


def icon(paths: str, size: int = 20, color: str = "#d9a35a", width: float = 1.6) -> str:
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
