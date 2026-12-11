"""Finding and starting OBS Studio."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

EXE = "obs64.exe"


def _registry_dir() -> Path | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg
        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for view in (0, getattr(winreg, "KEY_WOW64_32KEY", 0)):
                try:
                    with winreg.OpenKey(hive, r"SOFTWARE\OBS Studio", 0, winreg.KEY_READ | view) as k:
                        value, _ = winreg.QueryValueEx(k, "")
                        if value:
                            return Path(value)
                except OSError:
                    continue
    except Exception:
        pass
    return None


def candidates() -> list[Path]:
    out = []
    reg = _registry_dir()
    if reg:
        out.append(reg / "bin" / "64bit" / EXE)
    out += [Path(r"C:\Program Files\obs-studio\bin\64bit") / EXE,
            Path(r"C:\Program Files (x86)\obs-studio\bin\64bit") / EXE,
            Path(r"C:\Program Files (x86)\Steam\steamapps\common\OBS Studio\bin\64bit") / EXE]
    return out


def find_obs(settings) -> Path | None:
    if settings["obs_path"]:
        p = Path(settings["obs_path"])
        if p.is_dir():
            p = p / EXE
        return p if p.exists() else None
    return next((p for p in candidates() if p.exists()), None)


def running() -> bool:
    try:
        import psutil
        return any((p.info.get("name") or "").lower() == EXE for p in psutil.process_iter(["name"]))
    except Exception:
        return False


def launch(settings) -> str:
    """'started' | 'running' | 'missing'. OBS has to start from its own bin folder, or it can't find its files."""
    if running():
        return "running"
    exe = find_obs(settings)
    if not exe:
        return "missing"
    subprocess.Popen([str(exe)], cwd=str(exe.parent), close_fds=True)
    return "started"
