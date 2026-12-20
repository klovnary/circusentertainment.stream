"""A Start menu shortcut named "Stream Gear", so Windows Search finds the app by typing "stream".

The app is one portable exe with no installer, so nothing else puts it in the Start menu. The shortcut
is made the first time it runs and moved along if you move the exe; Settings can remove it.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

NAME = "Stream Gear"


def link_path() -> Path:
    base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{NAME}.lnk"


def _ps(script: str) -> bool:
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
                           capture_output=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def sync(settings) -> None:
    """Make, move or remove the shortcut to match the setting. Only for the built exe on Windows."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return

    def go():
        lnk, exe = link_path(), sys.executable
        if not settings["start_menu"]:
            try:
                lnk.unlink(missing_ok=True)
            except OSError:
                pass
            settings["shortcut_target"] = ""
            return
        if lnk.exists() and settings["shortcut_target"] == exe:
            return                                   # already right
        lnk.parent.mkdir(parents=True, exist_ok=True)
        ok = _ps(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({_q(str(lnk))});"
                 f"$s.TargetPath={_q(exe)};$s.WorkingDirectory={_q(str(Path(exe).parent))};"
                 f"$s.IconLocation={_q(exe + ',0')};$s.Description='Circus Entertainment Stream Gear';$s.Save()")
        if ok:
            settings["shortcut_target"] = exe

    threading.Thread(target=go, daemon=True, name="shortcut").start()
