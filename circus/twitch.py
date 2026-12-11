"""Twitch links. Opens them in your default Windows browser; the app never logs in to Twitch."""
from __future__ import annotations

import re
import webbrowser

_NAME = re.compile(r"^[A-Za-z0-9_]{1,25}$")


def clean_channel(text: str) -> str:
    """'https://www.twitch.tv/SomeName/' or '@SomeName' -> 'somename'. '' if it isn't a channel name."""
    t = (text or "").strip()
    t = re.sub(r"^(https?://)?(www\.|m\.)?twitch\.tv/", "", t, flags=re.I)
    t = t.split("?")[0].strip("/@ ").split("/")[0]
    return t.lower() if _NAME.match(t) else ""


def channel_url(channel: str) -> str:
    return f"https://www.twitch.tv/{channel}"


def manager_url(channel: str) -> str:
    return f"https://dashboard.twitch.tv/u/{channel}/stream-manager"


def chat_url(channel: str) -> str:
    return f"https://www.twitch.tv/popout/{channel}/chat?popout="


def open_twitch(settings) -> bool:
    """Twitch button: your channel or Stream Manager, whichever you picked. False if no channel is set."""
    ch = settings["twitch_channel"]
    if not ch:
        return False
    webbrowser.open(manager_url(ch) if settings["twitch_target"] == "manager" else channel_url(ch))
    return True
