"""Linux media backend using MPRIS via playerctl (Spotify, TIDAL, Cider, etc.)."""

from __future__ import annotations

import shutil
from pathlib import Path
import subprocess
from typing import Any, Optional
from urllib.parse import unquote, urlparse

import requests

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": "Sotto/2.0 (Linux)"})

_PREFERRED = (
    ("spotify", "Spotify"),
    ("tidal", "TIDAL"),
    ("cider", "Apple Music"),
    ("apple", "Apple Music"),
)


def _friendly_name(player_id: str) -> str:
    low = player_id.lower()
    for needle, label in _PREFERRED:
        if needle in low:
            return label
    return player_id.split(".")[0].capitalize()


def _run_playerctl(args: list[str], timeout: float = 2.0) -> str:
    try:
        res = subprocess.run(
            ["playerctl", *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return ""


def _read_art(art_url: str) -> Optional[bytes]:
    if not art_url:
        return None
    if art_url.startswith("file://"):
        try:
            p = Path(unquote(urlparse(art_url).path))
            if p.exists():
                return p.read_bytes()
        except Exception:
            return None
    if art_url.startswith(("http://", "https://")):
        try:
            r = _SESSION.get(art_url, timeout=4)
            if r.status_code == 200 and r.content:
                return r.content
        except Exception:
            return None
    return None


class LinuxPlayer:
    """Linux counterpart to SpotifySMTC powered by MPRIS / playerctl."""

    def __init__(self) -> None:
        self._has_playerctl = shutil.which("playerctl") is not None
        self._active_id: Optional[str] = None
        self._last_track_key: Optional[str] = None
        self._cached_thumb: Optional[bytes] = None

    def get_state(self) -> dict[str, Any]:
        if not self._has_playerctl:
            return {"active": False, "spotify_running": False, "player": None}

        raw_list = _run_playerctl(["-l"])
        ids = [line.strip() for line in raw_list.splitlines() if line.strip()]
        if not ids:
            return {"active": False, "spotify_running": False, "player": None}

        # Rank players: preferred names first, then currently playing
        supported: list[tuple[str, bool]] = []
        for pid in ids:
            status = _run_playerctl(["-p", pid, "status"]).lower()
            is_playing = status == "playing"
            supported.append((pid, is_playing))

        chosen_id: Optional[str] = None
        # 1. Playing preferred player
        for pid, playing in supported:
            if playing and any(k in pid.lower() for k, _ in _PREFERRED):
                chosen_id = pid
                break
        # 2. Any playing MPRIS player
        if chosen_id is None:
            for pid, playing in supported:
                if playing:
                    chosen_id = pid
                    break
        # 3. Stick to previously active player if still present
        if chosen_id is None and self._active_id in ids:
            chosen_id = self._active_id
        # 4. First preferred player, or first available
        if chosen_id is None:
            for pid, _ in supported:
                if any(k in pid.lower() for k, _ in _PREFERRED):
                    chosen_id = pid
                    break
        if chosen_id is None:
            chosen_id = ids[0]

        self._active_id = chosen_id
        player_name = _friendly_name(chosen_id)

        fmt = "{{status}}|||{{xesam:title}}|||{{xesam:artist}}|||{{xesam:album}}|||{{position}}|||{{mpris:length}}|||{{mpris:artUrl}}"
        meta = _run_playerctl(["-p", chosen_id, "metadata", "--format", fmt])
        if not meta:
            return {"active": False, "spotify_running": True, "player": player_name}

        parts = meta.split("|||")
        if len(parts) < 7 or not parts[1].strip():
            return {"active": False, "spotify_running": True, "player": player_name}

        status_s, title, artist, album, pos_us, len_us, art_url = [p.strip() for p in parts[:7]]
        try:
            pos_sec = max(0.0, float(pos_us) / 1_000_000.0) if pos_us else 0.0
        except Exception:
            pos_sec = 0.0
        try:
            dur_sec = max(0.0, float(len_us) / 1_000_000.0) if len_us else 0.0
        except Exception:
            dur_sec = 0.0

        track_key = f"{player_name}||{artist}||{title}||{album}"
        thumb_changed = False
        if track_key != self._last_track_key:
            self._last_track_key = track_key
            self._cached_thumb = _read_art(art_url)
            thumb_changed = True

        return {
            "active": True,
            "spotify_running": True,
            "player": player_name,
            "track_key": track_key,
            "title": title,
            "artist": artist,
            "album": album,
            "is_playing": status_s.lower() == "playing",
            "position": pos_sec,
            "duration": dur_sec,
            "thumbnail": self._cached_thumb if thumb_changed else None,
            "thumb_changed": thumb_changed,
        }

    def media_action(self, action: str) -> bool:
        if not self._has_playerctl or not self._active_id:
            return False
        cmd_map = {
            "play_pause": "play-pause",
            "next": "next",
            "prev": "previous",
        }
        cmd = cmd_map.get(action)
        if not cmd:
            return False
        _run_playerctl(["-p", self._active_id, cmd])
        return True

    def seek(self, position_sec: float) -> bool:
        if not self._has_playerctl or not self._active_id:
            return False
        pos = max(0.0, float(position_sec))
        _run_playerctl(["-p", self._active_id, "position", f"{pos:.2f}"])
        return True

    def close(self) -> None:
        pass
