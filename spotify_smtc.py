"""Optimized Windows SMTC reader for Spotify with cached SessionManager."""

from __future__ import annotations

import asyncio
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from typing import Any, Optional

from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSession as MediaSession,
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)
from winsdk.windows.storage.streams import DataReader


# Lightweight Win32 process check (zero subprocess overhead)
_TH32CS_SNAPPROCESS = 0x00000002
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


SUPPORTED_PLAYERS: tuple[tuple[str, str], ...] = (
    ("spotify", "Spotify"),
    ("applemusic", "Apple Music"),
    ("tidal", "TIDAL"),
)

SUPPORTED_PROCESSES = frozenset({"spotify.exe", "applemusic.exe", "tidal.exe"})


def _classify_app_id(app_id: str) -> Optional[str]:
    """Return friendly player name if app_id belongs to a supported player."""
    low = (app_id or "").lower()
    for needle, label in SUPPORTED_PLAYERS:
        if needle in low:
            return label
    return None


def is_spotify_process_running() -> bool:
    """Return True if Spotify, Apple Music, or TIDAL is running."""
    kernel32 = ctypes.windll.kernel32
    snap = kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
    if snap == _INVALID_HANDLE_VALUE or not snap:
        return False
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(entry)):
            return False
        while True:
            if entry.szExeFile.lower() in SUPPORTED_PROCESSES:
                return True
            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return False
    finally:
        kernel32.CloseHandle(snap)


async def _read_thumbnail_bytes(thumbnail_ref: Any) -> Optional[bytes]:
    """Read a Windows IRandomAccessStreamReference into raw PNG/JPEG bytes."""
    if not thumbnail_ref:
        return None
    try:
        stream = await thumbnail_ref.open_read_async()
        size = int(stream.size or 0)
        if size <= 0:
            return None
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        buf = bytearray(size)
        reader.read_bytes(buf)
        return bytes(buf)
    except Exception:
        return None


def _find_active_session(
    manager: SessionManager, preferred_app_id: Optional[str] = None
) -> Optional[tuple[MediaSession, str, str]]:
    """Return (session, app_id, player_name) from Spotify, Apple Music, or TIDAL.

    Priority:
    1. A supported session currently PLAYING.
    2. The previously tracked session (avoids jumping when you pause).
    3. The first available supported session.
    """
    candidates: list[tuple[MediaSession, str, str, bool]] = []
    for s in manager.get_sessions():
        app_id = s.source_app_user_model_id or ""
        player = _classify_app_id(app_id)
        if player is None:
            continue
        pb = s.get_playback_info()
        playing = pb is not None and pb.playback_status == PlaybackStatus.PLAYING
        candidates.append((s, app_id, player, playing))

    if not candidates:
        return None

    for s, app_id, player, playing in candidates:
        if playing:
            return (s, app_id, player)

    if preferred_app_id:
        for s, app_id, player, _ in candidates:
            if app_id == preferred_app_id:
                return (s, app_id, player)

    s, app_id, player, _ = candidates[0]
    return (s, app_id, player)


class SpotifySMTC:
    """Thread-affine async/sync bridge for Spotify, Apple Music, and TIDAL SMTC."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._manager: Optional[SessionManager] = None
        self._active_app_id: Optional[str] = None
        self._last_track_key: Optional[str] = None
        self._cached_thumb: Optional[bytes] = None
        self._last_raw_pos: float = -1.0
        self._last_pos_updated: Optional[datetime] = None
        self._miss_count: int = 0

    def _run(self, coro: Any) -> Any:
        return self._loop.run_until_complete(coro)

    async def _ensure_manager(self) -> SessionManager:
        if self._manager is None:
            self._manager = await SessionManager.request_async()
        return self._manager

    async def _get_state_async(self) -> dict[str, Any]:
        player_running = is_spotify_process_running()
        manager = await self._ensure_manager()
        found = _find_active_session(manager, self._active_app_id)
        if found is None:
            self._miss_count += 1
            if self._miss_count >= 2:
                # Periodically refresh SessionManager in case WinRT handle went stale
                self._manager = None
                self._miss_count = 0
            return {"active": False, "spotify_running": player_running, "player": None}

        session, app_id, player = found
        self._active_app_id = app_id
        self._miss_count = 0
        props = await session.try_get_media_properties_async()
        playback = session.get_playback_info()
        timeline = session.get_timeline_properties()

        title = (props.title or "").strip() if props else ""
        artist = (props.artist or "").strip() if props else ""
        album = (props.album_title or "").strip() if props else ""

        # Apple Music on Windows sometimes formats artist as "Artist — Album"
        if player == "Apple Music" and not album and " \u2014 " in artist:
            artist, album = [part.strip() for part in artist.split(" \u2014 ", 1)]

        if not title:
            return {"active": False, "spotify_running": player_running, "player": player}

        is_playing = (
            playback is not None
            and playback.playback_status == PlaybackStatus.PLAYING
        )

        pos_sec = 0.0
        dur_sec = 0.0
        if timeline is not None:
            pos_sec = max(0.0, timeline.position.total_seconds())
            dur_sec = max(0.0, timeline.end_time.total_seconds())
            if is_playing and timeline.last_updated_time is not None:
                try:
                    last_dt = timeline.last_updated_time
                    now_dt = datetime.now(timezone.utc)
                    elapsed = (now_dt - last_dt).total_seconds()
                    if 0.0 < elapsed < 3600.0:
                        pos_sec += elapsed
                except Exception:
                    pass
            if dur_sec > 0.0:
                pos_sec = min(pos_sec, dur_sec)

        track_key = f"{player}||{artist}||{title}||{album}"
        thumb_changed = False
        if track_key != self._last_track_key:
            self._last_track_key = track_key
            self._cached_thumb = await _read_thumbnail_bytes(
                props.thumbnail if props else None
            )
            thumb_changed = True

        return {
            "active": True,
            "spotify_running": True,
            "player": player,
            "track_key": track_key,
            "title": title,
            "artist": artist,
            "album": album,
            "is_playing": is_playing,
            "position": pos_sec,
            "duration": dur_sec,
            "thumbnail": self._cached_thumb if thumb_changed else None,
            "thumb_changed": thumb_changed,
        }

    async def _media_action_async(self, action: str) -> bool:
        manager = await self._ensure_manager()
        found = _find_active_session(manager, self._active_app_id)
        if found is None:
            return False
        session, _, _ = found
        if action == "play_pause":
            return bool(await session.try_toggle_play_pause_async())
        if action == "next":
            return bool(await session.try_skip_next_async())
        if action == "prev":
            return bool(await session.try_skip_previous_async())
        return False

    async def _seek_async(self, position_sec: float) -> bool:
        manager = await self._ensure_manager()
        found = _find_active_session(manager, self._active_app_id)
        if found is None:
            return False
        session, _, _ = found
        # WinRT expects playback position in 100-nanosecond ticks
        ticks = max(0, int(round(position_sec * 10_000_000)))
        return bool(await session.try_change_playback_position_async(ticks))

    def get_state(self) -> dict[str, Any]:
        """Fetch current Spotify playback state; resets cached manager on COM error."""
        try:
            return self._run(self._get_state_async())
        except Exception as exc:
            self._manager = None
            return {
                "active": False,
                "spotify_running": is_spotify_process_running(),
                "error": str(exc),
            }

    def media_action(self, action: str) -> bool:
        """Trigger play_pause, next, or prev on the Spotify SMTC session."""
        try:
            return self._run(self._media_action_async(action))
        except Exception:
            self._manager = None
            return False

    def seek(self, position_sec: float) -> bool:
        """Seek active SMTC session to position_sec."""
        try:
            return self._run(self._seek_async(position_sec))
        except Exception:
            self._manager = None
            return False

    def close(self) -> None:
        try:
            self._loop.close()
        except Exception:
            pass
