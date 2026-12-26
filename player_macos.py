"""macOS media backend using built-in osascript (Spotify & Apple Music)."""

from __future__ import annotations

import subprocess
from typing import Any, Optional

import requests

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": "Sotto/2.0 (macOS)"})


def _run_osa(script: str, timeout: float = 2.5) -> str:
    try:
        res = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return ""


def _app_running(app_name: str) -> bool:
    out = _run_osa(
        f'tell application "System Events" to (name of processes) contains "{app_name}"',
        timeout=1.5,
    )
    return out.lower() == "true"


def _fetch_bytes(url: str) -> Optional[bytes]:
    if not url or not url.startswith(("http://", "https://")):
        return None
    try:
        r = _SESSION.get(url, timeout=4)
        if r.status_code == 200 and r.content:
            return r.content
    except Exception:
        pass
    return None


def _lookup_itunes_art(title: str, artist: str) -> Optional[bytes]:
    """Lightweight fallback artwork lookup for Apple Music tracks."""
    try:
        r = _SESSION.get(
            "https://itunes.apple.com/search",
            params={"term": f"{artist} {title}".strip(), "entity": "song", "limit": 1},
            timeout=4,
        )
        if r.status_code == 200:
            results = r.json().get("results") or []
            if results:
                url = (results[0].get("artworkUrl100") or "").replace("100x100bb", "300x300bb")
                return _fetch_bytes(url)
    except Exception:
        pass
    return None


def _parse_float(raw: str) -> float:
    try:
        return max(0.0, float(raw.replace(",", ".")))
    except Exception:
        return 0.0


def _read_spotify() -> Optional[dict[str, Any]]:
    script = '''
    tell application "Spotify"
        set pState to player state as string
        if pState is "stopped" then return "STOPPED"
        set tName to name of current track
        set tArtist to artist of current track
        set tAlbum to album of current track
        set tDur to (duration of current track) / 1000
        set tPos to player position
        set tArt to artwork url of current track
        return pState & "|||" & tName & "|||" & tArtist & "|||" & tAlbum & "|||" & tPos & "|||" & tDur & "|||" & tArt
    end tell
    '''
    out = _run_osa(script)
    if not out or out == "STOPPED":
        return None
    parts = out.split("|||")
    if len(parts) < 7 or not parts[1].strip():
        return None
    pstate, title, artist, album, pos_s, dur_s, art_url = parts[:7]
    return {
        "player": "Spotify",
        "title": title.strip(),
        "artist": artist.strip(),
        "album": album.strip(),
        "is_playing": pstate.strip().lower() == "playing",
        "position": _parse_float(pos_s),
        "duration": _parse_float(dur_s),
        "art_url": art_url.strip(),
    }


def _read_apple_music() -> Optional[dict[str, Any]]:
    script = '''
    tell application "Music"
        set pState to player state as string
        if pState is "stopped" then return "STOPPED"
        set tName to name of current track
        set tArtist to artist of current track
        set tAlbum to album of current track
        set tDur to duration of current track
        set tPos to player position
        return pState & "|||" & tName & "|||" & tArtist & "|||" & tAlbum & "|||" & tPos & "|||" & tDur
    end tell
    '''
    out = _run_osa(script)
    if not out or out == "STOPPED":
        return None
    parts = out.split("|||")
    if len(parts) < 6 or not parts[1].strip():
        return None
    pstate, title, artist, album, pos_s, dur_s = parts[:6]
    return {
        "player": "Apple Music",
        "title": title.strip(),
        "artist": artist.strip(),
        "album": album.strip(),
        "is_playing": pstate.strip().lower() == "playing",
        "position": _parse_float(pos_s),
        "duration": _parse_float(dur_s),
        "art_url": "",
    }


class MacOSPlayer:
    """macOS counterpart to SpotifySMTC for Spotify and Apple Music."""

    def __init__(self) -> None:
        self._active_player: Optional[str] = None
        self._last_track_key: Optional[str] = None
        self._cached_thumb: Optional[bytes] = None

    def get_state(self) -> dict[str, Any]:
        spotify_open = _app_running("Spotify")
        music_open = _app_running("Music")
        any_running = spotify_open or music_open

        if not any_running:
            return {"active": False, "spotify_running": False, "player": None}

        candidates: list[dict[str, Any]] = []
        if spotify_open:
            sp = _read_spotify()
            if sp:
                candidates.append(sp)
        if music_open:
            am = _read_apple_music()
            if am:
                candidates.append(am)

        if not candidates:
            return {"active": False, "spotify_running": True, "player": self._active_player}

        chosen: Optional[dict[str, Any]] = None
        for c in candidates:
            if c["is_playing"]:
                chosen = c
                break
        if chosen is None and self._active_player:
            for c in candidates:
                if c["player"] == self._active_player:
                    chosen = c
                    break
        if chosen is None:
            chosen = candidates[0]

        player = chosen["player"]
        self._active_player = player
        title = chosen["title"]
        artist = chosen["artist"]
        album = chosen["album"]
        track_key = f"{player}||{artist}||{title}||{album}"

        thumb_changed = False
        if track_key != self._last_track_key:
            self._last_track_key = track_key
            if chosen.get("art_url"):
                self._cached_thumb = _fetch_bytes(chosen["art_url"])
            else:
                self._cached_thumb = _lookup_itunes_art(title, artist)
            thumb_changed = True

        return {
            "active": True,
            "spotify_running": True,
            "player": player,
            "track_key": track_key,
            "title": title,
            "artist": artist,
            "album": album,
            "is_playing": chosen["is_playing"],
            "position": chosen["position"],
            "duration": chosen["duration"],
            "thumbnail": self._cached_thumb if thumb_changed else None,
            "thumb_changed": thumb_changed,
        }

    def media_action(self, action: str) -> bool:
        app = "Music" if self._active_player == "Apple Music" else "Spotify"
        cmd_map = {
            "play_pause": "playpause",
            "next": "next track",
            "prev": "previous track",
        }
        cmd = cmd_map.get(action)
        if not cmd:
            return False
        _run_osa(f'tell application "{app}" to {cmd}')
        return True

    def seek(self, position_sec: float) -> bool:
        app = "Music" if self._active_player == "Apple Music" else "Spotify"
        pos = max(0.0, float(position_sec))
        _run_osa(f'tell application "{app}" to set player position to {pos:.2f}')
        return True

    def close(self) -> None:
        pass
