"""LRCLIB client with keep-alive session, smart ranking, and local + memory cache."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

import requests

def _resolve_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        if sys.platform == "darwin":
            d = Path.home() / "Library" / "Application Support" / "Sotto"
            d.mkdir(parents=True, exist_ok=True)
            return d
        if sys.platform != "win32":
            d = Path.home() / ".config" / "sotto"
            d.mkdir(parents=True, exist_ok=True)
            return d
        return Path(sys.executable).parent
    return Path(__file__).parent


BASE_DIR = _resolve_base_dir()
CACHE_DIR = BASE_DIR / "cache"
LRC_LINE_RE = re.compile(r"\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]")
LRCLIB_HEADERS = {
    "User-Agent": "Sotto/2.0 (desktop-lyrics-widget)"
}

_SESSION = requests.Session()
_SESSION.headers.update(LRCLIB_HEADERS)
_MEM_CACHE: dict[str, dict[str, Any]] = {}


def parse_lrc(lrc_text: str) -> list[dict[str, Any]]:
    """Parse LRC formatted text into sorted list of {time, text} dicts."""
    lines: list[dict[str, Any]] = []
    for raw in lrc_text.splitlines():
        matches = list(LRC_LINE_RE.finditer(raw))
        if not matches:
            continue
        text = raw[matches[-1].end() :].strip()
        for m in matches:
            mins = int(m.group(1))
            secs = int(m.group(2))
            frac_str = m.group(3) or "0"
            if len(frac_str) == 2:
                frac = int(frac_str) / 100.0
            elif len(frac_str) == 1:
                frac = int(frac_str) / 10.0
            else:
                frac = int(frac_str[:3]) / 1000.0
            timestamp = mins * 60.0 + secs + frac
            lines.append({"time": round(timestamp, 3), "text": text})

    lines.sort(key=lambda item: item["time"])
    cleaned: list[dict[str, Any]] = []
    for item in lines:
        if not item["text"] and cleaned and not cleaned[-1]["text"]:
            continue
        cleaned.append(item)
    return cleaned


def _cache_key(artist: str, title: str) -> str:
    return hashlib.sha256(f"{artist.lower()}::{title.lower()}".encode("utf-8")).hexdigest()[:20]


def _cache_path(key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{key}.json"


def _clean_title(title: str) -> str:
    """Strip common Spotify suffixes like '(feat. ...)' or '- Remastered'."""
    cleaned = re.sub(r"\s*[\(\[].*?[\)\]]", "", title)
    cleaned = re.sub(
        r"\s*-\s*(remaster|live|acoustic|radio edit|mono|stereo|explicit|deluxe|version|demo).*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned.strip() or title


def _primary_artist(artist: str) -> str:
    """Take the lead artist when Spotify concatenates collaborators."""
    parts = re.split(r"\s*(?:,|/|&|\bfeat\.?|\bft\.?)\s*", artist, maxsplit=1, flags=re.IGNORECASE)
    return (parts[0] if parts else artist).strip() or artist


def _score_candidate(item: dict[str, Any], title: str, artist: str, duration: float) -> float:
    score = 0.0
    if item.get("syncedLyrics"):
        score += 100.0
    elif item.get("plainLyrics"):
        score += 40.0
    else:
        return -1.0

    it_title = (item.get("trackName") or "").lower()
    it_artist = (item.get("artistName") or "").lower()
    if it_title == title.lower():
        score += 25.0
    elif _clean_title(it_title) == _clean_title(title).lower():
        score += 18.0
    if artist.lower() in it_artist or _primary_artist(artist).lower() in it_artist:
        score += 20.0

    it_dur = float(item.get("duration") or 0.0)
    if duration > 1.0 and it_dur > 1.0:
        diff = abs(it_dur - duration)
        if diff <= 2.0:
            score += 20.0
        elif diff <= 5.0:
            score += 12.0
        elif diff > 15.0:
            score -= 25.0
    return score


def _pick_best(candidates: list[dict[str, Any]], title: str, artist: str, duration: float) -> Optional[dict[str, Any]]:
    best: Optional[dict[str, Any]] = None
    best_score = 0.0
    for item in candidates:
        s = _score_candidate(item, title, artist, duration)
        if s > best_score:
            best_score = s
            best = item
    return best


def clear_cache() -> int:
    """Remove cached lyrics files from memory and disk."""
    _MEM_CACHE.clear()
    removed = 0
    if CACHE_DIR.exists():
        for p in CACHE_DIR.glob("*.json"):
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def fetch_lyrics(
    title: str,
    artist: str,
    album: str = "",
    duration: float = 0.0,
) -> dict[str, Any]:
    """Fetch synced or plain lyrics from memory cache, disk cache, or LRCLIB."""
    key = _cache_key(artist, title)
    if key in _MEM_CACHE:
        return _MEM_CACHE[key]

    cpath = _cache_path(key)
    if cpath.exists():
        try:
            cached = json.loads(cpath.read_text(encoding="utf-8"))
            _MEM_CACHE[key] = cached
            return cached
        except Exception:
            pass

    result: dict[str, Any] = {
        "found": False,
        "synced": False,
        "lines": [],
        "plain": [],
        "source": "lrclib",
    }

    data: Optional[dict[str, Any]] = None

    # 1. Exact match via /api/get
    params: dict[str, Any] = {"track_name": title, "artist_name": artist}
    if album:
        params["album_name"] = album
    if duration > 1.0:
        params["duration"] = int(round(duration))
    try:
        resp = _SESSION.get("https://lrclib.net/api/get", params=params, timeout=5)
        if resp.status_code == 200:
            cand = resp.json()
            if cand.get("syncedLyrics") or cand.get("plainLyrics"):
                data = cand
    except Exception:
        data = None

    # 2. Structured search with cleaned title & primary artist
    if not data or not data.get("syncedLyrics"):
        q_title = _clean_title(title)
        q_artist = _primary_artist(artist)
        for search_params in (
            {"track_name": q_title, "artist_name": q_artist},
            {"q": f"{q_artist} {q_title}".strip()},
        ):
            try:
                r = _SESSION.get("https://lrclib.net/api/search", params=search_params, timeout=5)
                if r.status_code == 200:
                    cands = r.json() or []
                    best = _pick_best(cands, title, artist, duration)
                    if best:
                        if not data or (best.get("syncedLyrics") and not data.get("syncedLyrics")):
                            data = best
                        if data and data.get("syncedLyrics"):
                            break
            except Exception:
                continue

    if data:
        synced_raw = data.get("syncedLyrics") or ""
        plain_raw = data.get("plainLyrics") or ""
        if synced_raw.strip():
            parsed = parse_lrc(synced_raw)
            if parsed:
                result = {
                    "found": True,
                    "synced": True,
                    "lines": parsed,
                    "plain": [],
                    "source": "lrclib",
                }
        if not result["found"] and plain_raw.strip():
            result = {
                "found": True,
                "synced": False,
                "lines": [],
                "plain": [ln.strip() for ln in plain_raw.splitlines()],
                "source": "lrclib",
            }

    # Cache hits on disk; cache misses in memory for this session to avoid API spam
    _MEM_CACHE[key] = result
    if result["found"]:
        try:
            cpath.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    return result
