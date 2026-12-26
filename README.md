<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>Lyrics that float softly above everything you do.</p>
  <p><strong><a href="https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe">Download for Windows</a></strong></p>
  <p><sub>Windows 10 &amp; 11 only · Works with Spotify, Apple Music, and TIDAL</sub></p>
  <p><strong>English</strong> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto floating softly over a Windows desktop" width="88%" />
</p>

<br />

## Music, brought into view.

No sign-in. No setup. Nothing heavy running in the background.  
**Sotto** floats softly on your desktop and follows whatever song you're playing — tinted to match your album cover.

- **Light on your PC.** Quietly runs alongside your work, videos, and games.
- **Smooth rounded glass.** Soft edges and gentle transparency on Windows 10 and 11.
- **Works with the apps you love.** Follows **Spotify**, **Apple Music**, and **TIDAL** automatically.
- **Always in sync.** Time-synced lyrics appear right on beat and stay saved on your computer.
- **Speaks your language.** Switch between **English**, **繁體中文**, **简体中文**, **Español**, **日本語**, and **한국어** anytime in Settings.

---

## Two ways to listen.

### Expanded view
See the lines before, now, and next as the song plays. Move your mouse over the card whenever you want playback controls, timing adjustments, transparency, or pin options.

<p align="center">
  <img src="assets/expanded-demo.gif" alt="Smooth scrolling lyrics in Expanded view" width="76%" />
</p>

### Compact bar
Double-click anywhere on the window to fold it into a clean floating bar — song title, artist, current line, next line, and playback buttons in one glance.

<p align="center">
  <img src="assets/compact-demo.gif" alt="Smooth line-to-line transition in Compact bar" width="84%" />
</p>

---

## How to install.

> **Windows 10 & 11** *(stable)* · **macOS & Linux** *([beta available in Releases](https://github.com/jacky3520/sotto-popup-lyrics/releases) — testing in progress; Linux uses `playerctl`)*

1. Click [**Download for Windows**](https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe) to save **`Sotto.exe`**.
2. Move it wherever you like — your **Desktop** or **Documents** folder works great.
3. **Double-click `Sotto.exe`** to open it.
   - *First time only:* Windows may show a blue *"Windows protected your PC"* box because Sotto is a new independent app. Click **More info**, then **Run anyway**.
4. Play a song in **Spotify**, **Apple Music**, or **TIDAL** — your lyrics appear right away.

There is no installer and nothing extra to download. When you no longer want Sotto, just delete `Sotto.exe`.

---

## How to use it.

| To do this | Do this |
| :--- | :--- |
| **Move it** | Drag anywhere inside the window |
| **Resize it** | Drag any edge or corner *(left or right edge in Compact bar)* |
| **Switch Expanded / Compact** | Double-click anywhere inside the window |
| **Jump to any moment** | Click or drag the bottom progress bar, or click any lyric line in Expanded view |
| **Browse lyrics** | Scroll with the mouse wheel in Expanded view |
| **Pause or skip songs** | Move your mouse over it *(always visible in Compact bar)* |
| **Fix slightly early / late lyrics** | Hover in Expanded view and click `-0.5` or `+0.5` *(click the middle number to reset)* |
| **Settings, Language & About** | Click the gear icon, or open from the taskbar icon |
| **Adjust see-through level** | Drag the slider in **Settings**, click the half-circle icon, or press `O` |
| **Keep above other windows** | Click the pin icon |
| **Hide or quit** | Click the Sotto icon in the bottom-right taskbar corner *(next to the clock)* |

### Let clicks pass right through
Watching a movie or playing a game? Right-click the **Sotto icon next to the clock** and choose **Click-Through Lock**. Your mouse clicks will pass straight through the lyrics. Uncheck it the same way when you want to move it again.

### Open automatically with your music
Sotto waits quietly near your clock and appears whenever you open Spotify, Apple Music, or TIDAL — then hides again when you close them.

To make it launch when you turn on your PC, right-click the **Sotto icon next to the clock** and check **Start on Windows Startup**.

### Keyboard shortcuts *(after clicking the window)*

| Key | Action |
| :--- | :--- |
| `Space` | Play or pause |
| `←` / `→` | Shift lyrics slightly earlier or later |
| `R` | Reset lyric timing |
| `M` | Switch between Expanded and Compact |
| `O` | Change transparency |

---

## Privacy & License

Your listening stays on your PC. Sotto has no account, no tracking, and no built-in lyrics library. Lyrics are fetched when you play a song from [LRCLIB](https://lrclib.net/) and stored only on your own computer.

Released under the [GNU GPL v3](LICENSE).

<details>
<summary><strong>For developers &amp; running from source</strong></summary>

<br />

- Clone or download the ZIP, then double-click **`setup.bat`** (creates `.venv`, installs Python packages, and launches Sotto). Afterwards, use **`run.bat`**.
- Built with **PyQt6** (`WA_TranslucentBackground` per-pixel alpha), Windows SMTC (`winsdk`), and [LRCLIB](https://lrclib.net/).
- Adaptive timers pause completely when idle or paused and animate at 60 fps only during transitions.
- When frozen via PyInstaller (`.github/workflows/build-windows.yml`), `settings.json` and `cache/` live next to `Sotto.exe`.
- Source files: `main.py`, `settings_dialog.py`, `i18n.py`, `spotify_smtc.py`, `player_macos.py`, `player_linux.py`, `lyrics_client.py`, `settings_store.py`.
- macOS (`osascript`) and Linux (`playerctl` / MPRIS) backends are currently in beta.

</details>

<sub>Sotto is an independent project and is not affiliated with, endorsed by, or sponsored by Spotify AB, Apple Inc., or TIDAL Music AS. All trademarks belong to their respective owners.</sub>
