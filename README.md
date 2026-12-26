<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>Lyrics that float softly above everything you do.</p>
  <p><sub>Named after <em>sotto voce</em> — quietly, beneath. Built for Spotify, Apple Music, and TIDAL on Windows 10 &amp; 11.</sub></p>
  <p><strong>English</strong> · <a href="README.zh-TW.md">繁體中文</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto floating smoothly over a Windows desktop" width="88%" />
</p>

<br />

## Music, brought into view.

No accounts to connect. No keys to set up. No heavy window slowing you down.  
**Sotto** rests quietly on your desktop, reads the song you are playing, and paints each line in time with the music — tinted softly to match your album cover.

- **Light on your PC.** Designed to stay out of the way of your games, work, and battery.
- **Looks at home everywhere.** Smooth rounded glass with no rough corners or harsh frames.
- **Works with the apps you love.** Seamlessly follows **Spotify**, **Apple Music**, and **TIDAL**.
- **Always in sync.** Time-synced lyrics download automatically and stay saved locally for instant replays.

---

## Two ways to listen.

### Expanded view
See the lines before, now, and next — scrolling smoothly as the song unfolds. Move your cursor over the card when you want playback controls, timing adjustments, transparency, or pin options.

<p align="center">
  <img src="assets/expanded-demo.gif" alt="Smooth scrolling lyrics in Expanded view" width="76%" />
</p>

### Compact bar
Double-click anywhere on the window to fold it into a sleek floating bar. Song title, artist, current line, next line, and playback controls — all in one glance.

<p align="center">
  <img src="assets/compact-demo.gif" alt="Smooth line-to-line transition in Compact bar" width="84%" />
</p>

---

## Get started in a minute.

Currently available on **Windows 10 & 11** *(macOS and Linux are on the roadmap)*.

1. **Download Sotto** — click the green **Code** button above → **Download ZIP**, and unzip it anywhere.
2. **Double-click `setup.bat`** — it sets up everything automatically and launches **Sotto** for you. *(If Python isn't installed yet, it opens the official download page; check **Add python.exe to PATH** during install.)*
3. **Press play** — open Spotify, Apple Music, or TIDAL, and your lyrics appear right away.

Next time, simply double-click **`run.bat`** for a silent launch with no console window.

*(Prefer no Python at all? Watch the [Releases](https://github.com/jacky3520/sotto/releases) page for standalone `Sotto.exe` builds.)*

---

## Effortless to control.

| What you want to do | How |
| :--- | :--- |
| **Move** | Drag anywhere inside the window |
| **Resize** | Drag any edge or corner *(left or right edge in Compact bar)* |
| **Switch Expanded / Compact** | Double-click anywhere inside the window |
| **Skip or pause** | Hover over the window *(or click right away in Compact bar)* |
| **Nudge lyric timing** | Hover in Expanded view and click `-0.5` or `+0.5` *(click the middle number to reset)* |
| **Change transparency** | Click the half-circle icon, or press `O` |
| **Keep above other apps** | Click the pin icon |
| **Hide or quit** | Click the icon in your Windows taskbar tray *(near the clock)* |

### Keyboard shortcuts *(when clicked)*

| Key | Action |
| :--- | :--- |
| `Space` | Play or pause |
| `←` / `→` | Move lyrics slightly earlier or later |
| `R` | Reset lyric timing |
| `M` | Switch between Expanded and Compact |
| `O` | Cycle transparency |

### Let it open with your music.
Sotto can wait quietly in your taskbar tray and appear automatically whenever you open Spotify, Apple Music, or TIDAL — then tuck itself back away when you close them.

To turn this on when your PC starts:
1. Press `Win + R`, type `shell:startup`, and press **Enter**.
2. Right-click inside that folder → **New → Shortcut**.
3. Set **Target** to `".venv\Scripts\pythonw.exe" "<folder>\main.py" --follow-spotify`.

To lock the widget so clicks pass straight through *(great for games or movies)*, right-click the **tray icon** and check **Click-Through Lock**. Uncheck it from the tray anytime to unlock.

---

## Roadmap

- **One-click Windows app (`Sotto.exe`)** — automated GitHub Actions build workflow included so releases require zero setup.
- **macOS & Linux** — Sotto currently relies on Windows' native media controls. Future ports using macOS MediaRemote / AppleScript and Linux MPRIS are welcome!

---

<details>
<summary><strong>For developers &amp; curious minds</strong></summary>

<br />

- Built natively with **PyQt6** using true per-pixel transparency (`WA_TranslucentBackground`) for crisp rounded corners on both Windows 10 and 11.
- Reads active track metadata from Windows System Media Transport Controls (`winsdk`) — prioritizing whichever supported player is actively playing.
- Fetches time-synced `.lrc` lyrics from [LRCLIB](https://lrclib.net/) and caches them locally in `cache/` (gitignored).
- Adaptive timers pause completely when idle or paused and animate at 60 fps only during transitions.
- Main files: `main.py` (UI & animations), `spotify_smtc.py` (multi-player detection), `lyrics_client.py` (LRCLIB & caching), `settings_store.py` (window preferences).

</details>

---

## Privacy & License

Your listening stays on your PC. Sotto does not require a login, does not send analytics, and does not include any music files or lyrics databases. Lyrics are fetched on demand from [LRCLIB](https://lrclib.net/) and saved only on your own device.

Released under the [MIT License](LICENSE). Note that `PyQt6` is distributed under the GPL v3 (or a commercial license).

<sub>Sotto is an independent project and is not affiliated with, endorsed by, or sponsored by Spotify AB, Apple Inc., or TIDAL Music AS. All trademarks belong to their respective owners.</sub>
