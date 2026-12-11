"""Spotify tracker: reads the song Windows already knows about (the same info as the media pop-up
from your volume keys). No Spotify login, no API key, no plugin.

The app serves it for OBS at /np.json, with the cover at /np/cover, and the styled box at
/overlay/now-playing.
"""
from __future__ import annotations

import asyncio
import hashlib
import sys
import threading
from datetime import datetime, timezone

EMPTY = {"status": "stopped", "title": "", "artists": [], "album": "", "progress": 0, "duration": 0,
         "cover_url": "", "source": ""}


def _ms(td) -> int:
    try:
        return int(td.total_seconds() * 1000)
    except Exception:
        return 0


class NowPlaying:
    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.Lock()
        self.state = dict(EMPTY)
        self.cover = {"bytes": b"", "type": "image/jpeg", "key": ""}
        self.available = sys.platform == "win32"
        self.error = ""
        self._loop: asyncio.AbstractEventLoop | None = None
        self._session = None
        self._last_song = None

    # ------------------------------------------------------------ public
    @property
    def tracking(self) -> bool:
        return bool(self.settings["spotify_tracking"]) and self.available

    def set_tracking(self, on: bool) -> None:
        self.settings["spotify_tracking"] = bool(on)
        if not on:
            with self.lock:
                self.state = dict(EMPTY)
            self._last_song = None

    def snapshot(self) -> dict:
        with self.lock:
            return dict(self.state)

    def song_line(self) -> str:
        s = self.snapshot()
        if not s["title"]:
            return ""
        artist = ", ".join(s["artists"])
        return f"{s['title']} · {artist}" if artist else s["title"]

    def skip(self) -> None:
        if self._loop and self._session:
            asyncio.run_coroutine_threadsafe(self._skip(), self._loop)

    def start(self) -> None:
        if self.available:
            threading.Thread(target=self._run, daemon=True, name="now-playing").start()

    # ------------------------------------------------------------ worker
    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        try:
            self._loop.run_until_complete(self._watch())
        except Exception as e:
            self.error = f"Spotify tracker stopped: {e}"
            self.available = False

    async def _skip(self):
        try:
            await self._session.try_skip_next_async()
        except Exception:
            pass

    async def _read_thumbnail(self, ref) -> bytes:
        from winrt.windows.storage.streams import Buffer, DataReader, InputStreamOptions
        if ref is None:
            return b""
        stream = await ref.open_read_async()
        size = int(stream.size)
        if size <= 0:
            return b""
        buf = Buffer(size)
        await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
        try:
            return bytes(memoryview(buf))[: buf.length]
        except TypeError:
            reader = DataReader.from_buffer(buf)
            out = bytearray(buf.length)
            reader.read_bytes(out)
            return bytes(out)

    def _pick(self, manager):
        want = (self.settings["spotify_app"] or "").lower()
        if not want:
            return manager.get_current_session()
        for s in manager.get_sessions():
            if want in (s.source_app_user_model_id or "").lower():
                return s
        return None

    async def _watch(self):
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as MediaManager,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
        )
        manager = await MediaManager.request_async()
        while True:
            if not self.tracking:
                await asyncio.sleep(1)
                continue
            try:
                session = self._pick(manager)
                self._session = session
                if session is None:
                    with self.lock:
                        self.state = dict(EMPTY)
                    await asyncio.sleep(1)
                    continue
                props = await session.try_get_media_properties_async()
                playing = session.get_playback_info().playback_status == PlaybackStatus.PLAYING
                tl = session.get_timeline_properties()
                position = _ms(tl.position)
                duration = _ms(tl.end_time) - _ms(tl.start_time)
                if playing and tl.last_updated_time:     # Windows only updates the position now and then
                    try:
                        position += int((datetime.now(timezone.utc) - tl.last_updated_time).total_seconds() * 1000)
                    except Exception:
                        pass
                if duration > 0:
                    position = max(0, min(position, duration))
                key = f"{props.title}|{props.artist}"
                if key != self._last_song:
                    self._last_song = key
                    try:
                        data = await self._read_thumbnail(props.thumbnail)
                    except Exception:
                        data = b""
                    self.cover = {"bytes": data, "type": "image/png" if data[:4] == b"\x89PNG" else "image/jpeg",
                                  "key": hashlib.md5(data).hexdigest()[:10] if data else ""}
                with self.lock:
                    self.state = {
                        "status": "playing" if playing else "paused",
                        "title": props.title or "",
                        "artists": [a.strip() for a in (props.artist or "").split(",") if a.strip()],
                        "album": props.album_title or "",
                        "progress": position,
                        "duration": max(duration, 0),
                        "cover_url": f"/np/cover?{self.cover['key']}" if self.cover["key"] else "",
                        "source": session.source_app_user_model_id or "",
                    }
                self.error = ""
            except Exception as e:      # Spotify restarts, sleep/wake: keep going
                self.error = str(e)
                await asyncio.sleep(2)
            await asyncio.sleep(1)
