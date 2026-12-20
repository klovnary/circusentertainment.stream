"""Reads your Twitch chat so commands like !tink can count. Read-only and anonymous.

Twitch lets anyone read a public channel's chat without an account, a login or registering an app
(it's how chat pop-outs and many overlays work): we connect as an anonymous viewer ("justinfan…"),
join your channel and only look for the counters' commands. We never send anything to chat; replying
would need a bot account and a token, which this doesn't use.
"""
from __future__ import annotations

import random
import socket
import ssl
import threading
import time

HOST, PORT = "irc.chat.twitch.tv", 6697


class ChatReader:
    def __init__(self, get_channel, on_message):
        self.get_channel = get_channel        # () -> channel name or ""
        self.on_message = on_message          # (user, text)
        self.state = "off"                    # off | connecting | live | error
        self.channel = ""
        self._stop = threading.Event()
        self._thread = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="twitch-chat")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self.state = "off"

    def restart(self) -> None:
        self.stop()
        threading.Timer(1.0, self.start).start()

    def _run(self) -> None:
        wait = 2
        while not self._stop.is_set():
            ch = (self.get_channel() or "").lower()
            if not ch:
                self.state = "off"
                self._stop.wait(5)
                continue
            self.channel, self.state = ch, "connecting"
            try:
                self._session(ch)
                wait = 2
            except Exception:
                self.state = "error"
            if not self._stop.is_set():
                self._stop.wait(wait)
                wait = min(60, wait * 2)
        self.state = "off"

    def _session(self, ch: str) -> None:
        raw = socket.create_connection((HOST, PORT), timeout=10)
        sock = ssl.create_default_context().wrap_socket(raw, server_hostname=HOST)
        sock.settimeout(1.0)
        nick = f"justinfan{random.randint(10000, 99999)}"
        sock.sendall(f"NICK {nick}\r\nJOIN #{ch}\r\n".encode())
        buf, last = b"", time.time()
        try:
            while not self._stop.is_set() and (self.get_channel() or "").lower() == ch:
                try:
                    data = sock.recv(4096)
                    if not data:
                        return
                    buf += data
                    last = time.time()
                except socket.timeout:
                    if time.time() - last > 360:          # Twitch pings every ~5 minutes
                        return
                    continue
                *lines, buf = buf.split(b"\r\n")
                for line in lines:
                    s = line.decode("utf-8", "replace")
                    if s.startswith("PING"):
                        sock.sendall(s.replace("PING", "PONG", 1).encode() + b"\r\n")
                    elif " 366 " in s or " JOIN #" in s:
                        self.state = "live"
                    elif " PRIVMSG #" in s and s.startswith(":"):
                        user = s[1:s.find("!")]
                        text = s.split(" :", 1)[1] if " :" in s else ""
                        self.on_message(user, text)
        finally:
            try:
                sock.close()
            except OSError:
                pass
