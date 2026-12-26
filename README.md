<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>Lyrics that float softly above everything you do.</p>
  <p><sub>For Spotify, Apple Music, and TIDAL on Windows 10 &amp; 11.</sub></p>
  <p><strong>English</strong> · <a href="README.zh-TW.md">繁體中文</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto floating smoothly over a Windows desktop" width="88%" />
</p>

<br />

## Music, brought into view.

No accounts to connect. No keys to set up. No heavy window slowing you down.  
**Sotto** sits quietly on your desktop, picks up whatever you're playing, and shows each line in time with the music — tinted softly to match your album cover.

- **Light on your PC.** Stays out of the way of games, work, and battery life.
- **Clean rounded glass.** Smooth corners and soft shadows on both Windows 10 and 11.
- **Works across players.** Follows **Spotify**, **Apple Music**, and **TIDAL** automatically.
- **Always in sync.** Time-synced lyrics load on demand and stay saved locally for instant replays.

---

## Two ways to listen.

### Expanded view
See the lines before, now, and next as the song plays. Hover over the card for playback controls, timing nudges, transparency, compact toggle, and pin.

<p align="center">
  <img src="assets/expanded-demo.gif" alt="Smooth scrolling lyrics in Expanded view" width="76%" />
</p>

### Compact bar
Double-click anywhere to fold it into a sleek floating bar — song title, artist, current line, next line, and playback controls in one glance.

<p align="center">
  <img src="assets/compact-demo.gif" alt="Smooth line-to-line transition in Compact bar" width="84%" />
</p>

---

## Get started.

Available on **Windows 10 & 11** *(macOS and Linux are on the roadmap)*.

### Option 1: Portable app *(recommended — no install, no Python)*
1. Download [**`Sotto.exe`**](https://github.com/jacky3520/sotto/releases/latest/download/Sotto.exe).
2. Double-click it and press play in Spotify, Apple Music, or TIDAL. *(To remove it later, just delete the file.)*

*(Because `Sotto.exe` isn't code-signed, Windows SmartScreen may ask once — click **More info → Run anyway**.)*

### Option 2: Run from source
1. Click the green **Code → Download ZIP** button and unzip it anywhere.
2. Double-click **`setup.bat`** — it handles Python setup and launches Sotto automatically.
3. Next time, double-click **`run.bat`** for a silent launch.

---

## Controls

| Action | How |
| :--- | :--- |
| **Move** | Drag anywhere inside the window |
| **Resize** | Drag any edge or corner *(left or right edge in Compact bar)* |
| **Switch Expanded / Compact** | Double-click anywhere inside the window |
| **Skip or pause** | Hover over the window *(always visible in Compact bar)* |
| **Nudge lyric timing** | Hover in Expanded view and click `-0.5` or `+0.5` *(click the middle number to reset)* |
| **Change transparency** | Click the half-circle icon, or press `O` |
| **Keep on top** | Click the pin icon |
| **Hide or quit** | Click the icon in your Windows system tray *(near the clock)* |

### Keyboard shortcuts *(when clicked)*

| Key | Action |
| :--- | :--- |
| `Space` | Play or pause |
| `←` / `→` | Move lyrics earlier or later (`0.5s`) |
| `R` | Reset lyric timing |
| `M` | Toggle Expanded / Compact |
| `O` | Cycle transparency |

### Open with your music
Sotto can sit quietly in the system tray, appear automatically when you open Spotify, Apple Music, or TIDAL, and hide again when you close them.

To start it with Windows:
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Create a shortcut in that folder pointing to `Sotto.exe --follow-spotify` *(or `.venv\Scripts\pythonw.exe "<folder>\main.py" --follow-spotify` if running from source)*.

For games or movies, right-click the **tray icon** and enable **Click-Through Lock** so clicks pass straight through the window. Uncheck it from the tray anytime to unlock.

---

## Roadmap

- **macOS & Linux** — Sotto currently uses Windows' native media controls. Future ports using macOS MediaRemote / AppleScript and Linux MPRIS are welcome.

---

<details>
<summary><strong>For developers</strong></summary>

<br />

- Built natively with **PyQt6** using true per-pixel transparency (`WA_TranslucentBackground`) for crisp rounded corners on Windows 10 and 11.
- Reads track metadata from Windows System Media Transport Controls (`winsdk`), prioritizing whichever supported player is currently playing.
- Fetches synced `.lrc` lyrics from [LRCLIB](https://lrclib.net/) and caches them locally in `cache/` (gitignored).
- Adaptive timers pause completely when idle or paused and animate at 60 fps only during transitions.
- When frozen with PyInstaller, `settings.json` and `cache/` are stored next to `Sotto.exe`.
- Files: `main.py`, `spotify_smtc.py`, `lyrics_client.py`, `settings_store.py`.

</details>

---

## Privacy & License

Your listening stays on your PC. Sotto has no login, no analytics, and no bundled lyrics database — lyrics are fetched on demand from [LRCLIB](https://lrclib.net/) and cached locally on your device.

Released under the [GNU GPL v3](LICENSE).

<sub>Sotto is an independent project and is not affiliated with, endorsed by, or sponsored by Spotify AB, Apple Inc., or TIDAL Music AS. All trademarks belong to their respective owners.</sub>
