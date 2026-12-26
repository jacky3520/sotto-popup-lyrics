"""Persistent lightweight JSON settings for Spotify Pop-up Lyrics."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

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
SETTINGS_PATH = BASE_DIR / "settings.json"

DEFAULTS: dict[str, Any] = {
    "x": None,
    "y": None,
    "width": 410,
    "height": 300,
    "compact": False,
    "compact_width": 460,
    "opacity_idx": 0,  # legacy preset index fallback: 0=0.78, 1=0.90, 2=0.62, 3=0.44
    "opacity": None,  # custom 10..100 percentage; None falls back to opacity_idx
    "font_size_idx": 1,  # 0=small, 1=normal, 2=large
    "on_top": True,
    "follow_spotify": True,
    "language": "",  # "" = auto-detect on first run
}


def load_settings() -> dict[str, Any]:
    data = dict(DEFAULTS)
    if SETTINGS_PATH.exists():
        try:
            loaded = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update({k: v for k, v in loaded.items() if k in DEFAULTS})
        except Exception:
            pass
    return data


def save_settings(data: dict[str, Any]) -> None:
    try:
        clean = {k: data.get(k, DEFAULTS[k]) for k in DEFAULTS}
        SETTINGS_PATH.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    except Exception:
        pass
