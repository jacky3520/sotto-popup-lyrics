<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Pop-up Lyrics Icon" />
  <h1>Pop-up Lyrics</h1>
  <p><strong>A lightweight, frameless, floating desktop lyrics widget for Windows.</strong></p>
  <p>Works with <strong>Spotify</strong>, <strong>Apple Music</strong>, and <strong>TIDAL</strong> — zero API keys, zero login, zero Electron bloat.</p>

  <p>
    <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-22252A?style=flat-square&logo=windows&logoColor=E8D5B5" alt="Windows 10 | 11" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-22252A?style=flat-square&logo=python&logoColor=E8D5B5" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/UI-PyQt6%20Native-22252A?style=flat-square" alt="PyQt6 Native" />
    <img src="https://img.shields.io/badge/lyrics-LRCLIB-22252A?style=flat-square" alt="LRCLIB" />
    <img src="https://img.shields.io/badge/license-MIT-22252A?style=flat-square" alt="MIT License" />
  </p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Live translucent glass widget floating over desktop wallpaper" width="88%" />
  <br />
  <sub><em>Live capture on Windows 10 (4K) — true per-pixel alpha glass, zero corner artifacts, adaptive accent tint</em></sub>
</p>

<br />

<p align="center">
  <img src="assets/expanded-preview.png" alt="Expanded Card Mode — resting and hover controls" width="100%" />
</p>

<p align="center">
  <img src="assets/expanded-demo.gif" alt="Expanded Card Mode — smooth synced lyrics scrolling animation" width="66%" />
</p>

---

## Why Pop-up Lyrics?

Most desktop lyrics overlays rely on Electron or WebView2, eat 400–600 MB of RAM, leave ugly square corner artifacts on Windows 10, or require developer API tokens just to read what you're playing.

**Pop-up Lyrics** is built natively with **PyQt6** and **Windows SMTC** (System Media Transport Controls):

- **True rounded glass corners on Windows 10 & 11** — real per-pixel alpha (`WA_TranslucentBackground`) with soft multi-layer drop shadows. No white boxes, no jagged clipping.
- **Tiny resource footprint** — uses ~75–150 MB RAM and ~0.07% steady CPU (runs `60fps` only during scroll/fade transitions, pauses timers completely when idle).
- **Zero setup / no API keys** — reads playback directly from Windows and fetches synced `.lrc` lyrics on demand from [LRCLIB](https://lrclib.net/).
- **Multi-player smart switching** — supports **Spotify**, **Apple Music**, and **TIDAL**, automatically prioritizing whichever player is actively playing.
- **Clean, calm aesthetic** — smoked obsidian glass, hairline rim, feathered alpha lyrics mask, and a subtle harmonized tint sampled directly from your album art.

---

## Modes & Previews

### Expanded Card Mode
Full multi-line synced lyrics with expo-out smooth scrolling, feathered top/bottom fade edges, and full-width track metadata at rest. Hover to reveal playback controls, `-0.5s` / `+0.5s` sync adjustment, transparency, compact toggle, pin, hide, and close.

### All-in-One Compact Bar Mode
Double-click anywhere on the widget (or click the compact icon) to switch into a sleek `96px` floating bar with **song name, artist, active lyric, next-line preview, and always-visible playback controls**.

<p align="center">
  <img src="assets/compact-demo.gif" alt="Compact Bar Mode — smooth crossfade lyric transition" width="78%" />
</p>

<p align="center">
  <img src="assets/compact-preview.png" alt="Compact Bar Mode — resting and hover states" width="88%" />
</p>

### Graceful No-Lyrics Fallback
When an instrumental or track without lyrics plays, the bar cleanly centers the song name and artist instead of showing a cluttered error message.

<p align="center">
  <img src="assets/fallback-preview.png" alt="Clean fallback view when no lyrics exist" width="88%" />
</p>

---

## Features

| Feature | Details |
| :--- | :--- |
| **Supported Players** | Spotify, Apple Music (Windows app), and TIDAL |
| **Zero API Setup** | Uses Windows SMTC (`winsdk`) + public [LRCLIB](https://lrclib.net/) API |
| **True Per-Pixel Alpha** | Smooth anti-aliased rounded corners & layered drop shadow on Win10 & Win11 |
| **Adaptive Album Art** | Strips Spotify's SMTC border/badge automatically & extracts a muted accent tint |
| **Two Switchable Modes** | Expanded multi-line card & all-in-one Compact Bar (`double-click` to toggle) |
| **Freely Resizable** | Drag any of the 4 edges or 4 corners (`left`/`right` edges in Compact Mode) |
| **Smart Lyrics Matching** | Handles CJK & multilingual titles, strips `(feat. ...)` tags, ranks by duration |
| **Auto Follow Player** | Optional `--follow-spotify` flag auto-shows on launch & hides when players close |
| **Click-Through Lock** | Toggle via System Tray menu to pass mouse clicks through over games or video |
| **Local Caching** | Caches fetched lyrics locally in `cache/` (gitignored) for instant replay |
| **4 Transparency Levels** | Cycle opacity anytime (`O` key or top-right contrast icon) |

---

## Quick Start

### Prerequisites
- **Windows 10 (22H2+)** or **Windows 11**
- **Python 3.10+** (tested on Python 3.11)

### Installation

```powershell
git clone https://github.com/jacky3520/popup-lyrics.git
cd popup-lyrics

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Run

Double-click **`run.bat`** (launches silently with no console window), or run:

```powershell
# Normal launch (shows immediately)
.\.venv\Scripts\pythonw.exe main.py

# Follow mode (waits in tray, auto-shows/hides with Spotify, Apple Music, or TIDAL)
.\.venv\Scripts\pythonw.exe main.py --follow-spotify
```

---

## Usage & Controls

### Mouse
- **Move**: Drag anywhere inside the card
- **Resize**: Drag any edge or corner (in Compact Mode, drag the left or right edge)
- **Toggle Compact / Expanded**: Double-click anywhere inside the card
- **Scroll Plain Lyrics**: Mouse wheel (when a track only has unsynced lyrics)
- **System Tray Icon**: Left-click to Show/Hide; right-click for **Auto Show/Hide with Player**, **Compact Bar Mode**, **Always on Top**, **Click-Through Lock**, **Reset Position**, and **Quit (Stop Watching)**

### Keyboard Shortcuts *(when the widget is focused)*

| Key | Action |
| :--- | :--- |
| `Space` | Play / Pause |
| `←` / `→` | Adjust lyric sync `-0.5s` / `+0.5s` |
| `R` | Reset lyric sync offset to `0.0s` |
| `M` | Toggle Compact Bar / Expanded Card mode |
| `O` | Cycle transparency level |

### Auto-Start on Windows Boot *(Optional)*
Create a shortcut in your Startup folder (`Win + R` → `shell:startup`):
- **Target**: `<path-to-repo>\.venv\Scripts\pythonw.exe`
- **Arguments**: `"<path-to-repo>\main.py" --follow-spotify`
- **Start in**: `<path-to-repo>`

---

## How It Works

```text
Spotify / Apple Music / TIDAL
        │
        ▼  Windows SMTC (WinRT via winsdk, cached SessionManager)
   spotify_smtc.py  ──► Background QThread (adaptive 420ms–1400ms polling)
        │
        ▼  Track metadata (title, artist, album, duration, cover art)
  lyrics_client.py  ──► Local memory + disk cache  ──► LRCLIB REST API
        │
        ▼  Synced .lrc lines + harmonized album tint
      main.py       ──► Native PyQt6 WA_TranslucentBackground renderer
```

---

## Project Structure

```text
├── main.py             # Native PyQt6 translucent UI, animations, tray, resizing
├── spotify_smtc.py     # Multi-player Windows SMTC reader & Win32 process check
├── lyrics_client.py    # LRCLIB client, LRC parser, smart ranking & local cache
├── settings_store.py   # Lightweight JSON persistence (gitignored settings.json)
├── requirements.txt    # Minimal Python dependencies (PyQt6, requests, winsdk)
├── run.bat             # Silent launcher (pythonw.exe, no console window)
├── app_icon.png        # Original app icon
├── app.ico             # Windows icon file
└── assets/             # Original copyright-safe README preview images
```

---

## License & Legal Notes

- **Source License**: [MIT License](LICENSE). Note that `PyQt6` is distributed by Riverbank Computing under the **GPL v3** (or a commercial license); if you redistribute compiled binaries bundling PyQt6, review PyQt6's licensing terms.
- **Lyrics & Privacy**: This repository **does not bundle any copyrighted lyrics databases, audio files, or personal user data**. Lyrics are fetched on demand directly from [LRCLIB](https://lrclib.net/) to your local machine and cached in `cache/` (excluded via `.gitignore`).
- **Disclaimer**: This is an independent community project and is **not affiliated with, endorsed by, or sponsored by Spotify AB, Apple Inc., or TIDAL Music AS**. All trademarks belong to their respective owners.
