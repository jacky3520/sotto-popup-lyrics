<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>浮在桌面上的極簡歌詞小工具。</p>
  <p><strong><a href="https://github.com/jacky3520/sotto/releases/latest/download/Sotto.exe">下載 Windows 版</a></strong></p>
  <p><sub>僅支援 Windows 10 / 11 · 搭配 Spotify、Apple Music、TIDAL 使用</sub></p>
  <p><a href="README.md">English</a> · <strong>繁體中文</strong></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto 浮在桌面上的半透明效果" width="88%" />
</p>

<br />

## 乾淨、輕巧、點開就能用。

不用登入、不用設定，也不用裝任何額外程式。  
**Sotto** 會靜靜浮在桌面上，跟著你正在播放的歌顯示同步歌詞，並自動配合專輯封面調整配色。

- **省資源：** 不佔電腦效能，邊工作、看影片或打遊戲都不卡頓。
- **柔和透明圓角：** 沒有黑框或方角，在 Windows 10 與 11 上都自然融入桌布。
- **多播放器通用：** 自動跟著 **Spotify**、**Apple Music** 與 **TIDAL** 切換。
- **即時同步：** 歌詞自動出現，聽過的歌存在本機，下次秒開。

---

## 兩種顯示方式

### 展開模式
前後幾句歌詞一起看，隨著歌曲平順捲動。滑鼠移過去才會出現播放、時間微調、透明度、縮小與置頂按鈕。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展開模式的歌詞捲動動畫" width="76%" />
</p>

### 精簡條
雙擊視窗任意地方，就能收成一條清爽的懸浮列 — 歌名、歌手、當下歌詞、下一句跟播放按鈕一眼看完。

<p align="center">
  <img src="assets/compact-demo.gif" alt="精簡條的歌詞切換動畫" width="84%" />
</p>

---

## 怎麼安裝

> **Windows 10 / 11** *（穩定版）* · **macOS / Linux** *（[Releases 提供 Beta 測試版](https://github.com/jacky3520/sotto/releases)，Linux 需安裝 `playerctl`）*

1. 點這裡 [**下載 Windows 版**](https://github.com/jacky3520/sotto/releases/latest/download/Sotto.exe)，會得到一個 **`Sotto.exe`** 檔案。
2. 把它放在任何你喜歡的位置（例如「桌面」或「文件」資料夾）。
3. **點兩下 `Sotto.exe`** 打開。
   - *第一次開啟時*：因為是新的獨立小工具，Windows 可能會跳出藍色「Windows 已保護您的電腦」提示，點「**其他資訊**」再點「**仍要執行**」就好。
4. 打開 **Spotify**、**Apple Music** 或 **TIDAL** 播放音樂，歌詞就會自動出現。

完全免安裝。之後如果不想用了，直接把 `Sotto.exe` 刪掉就乾淨移除了。

---

## 怎麼操作

| 想做的事 | 操作方式 |
| :--- | :--- |
| **移動位置** | 拖曳視窗內任意地方 |
| **調整大小** | 拖曳任意邊緣或角落 *（精簡條拖左右兩側）* |
| **切換展開 / 精簡** | 雙擊視窗任意地方 |
| **暫停或切歌** | 滑鼠移過去點按鈕 *（精簡條直接顯示）* |
| **歌詞慢了或快了** | 展開模式移上去點 `-0.5` 或 `+0.5` *（點中間數字歸零）* |
| **調整透明度** | 點半圓圖示，或按 `O` |
| **保持在最上層** | 點圖釘圖示 |
| **隱藏或關閉** | 點螢幕右下角（時鐘旁邊）的 Sotto 圖示 |

### 讓滑鼠直接穿過去
看影片或玩遊戲怕不小心點到？對**右下角時鐘旁的 Sotto 圖示按右鍵**，勾選 **Click-Through Lock**，滑鼠點擊就會直接穿透過去。要重新移動時，再從同一個地方取消勾選就好。

### 開機自動待命
想每次開電腦就自動準備好，打開音樂程式時歌詞跟著跳出來：
1. 對 **`Sotto.exe`** 按右鍵 → **複製**。
2. 按 **`Win + R`**，輸入 **`shell:startup`**，按 **Enter**。
3. 在跳出來的資料夾空白處按右鍵 → **貼上捷徑**。

### 鍵盤快捷鍵 *（點一下視窗後可用）*

| 按鍵 | 功能 |
| :--- | :--- |
| `Space` | 播放 / 暫停 |
| `←` / `→` | 歌詞提前或延後 `0.5s` |
| `R` | 重設歌詞時間 |
| `M` | 切換展開 / 精簡 |
| `O` | 調整透明度 |

---

## 隱私與授權

你的聽歌紀錄不會離開自己的電腦。Sotto 不用帳號、沒有追蹤分析，也不內建歌詞庫；歌詞是在播放當下向 [LRCLIB](https://lrclib.net/) 查詢，並只存在你自己的電腦裡。

本專案採用 [GNU GPL v3](LICENSE) 授權。

<details>
<summary><strong>給開發者 / 從原始碼執行</strong></summary>

<br />

- 下載 ZIP 解壓縮後雙擊 **`setup.bat`**（會自動建立 `.venv`、安裝套件並啟動 Sotto）；之後可用 **`run.bat`** 啟動。
- 使用原生 **PyQt6**（`WA_TranslucentBackground`）、Windows SMTC（`winsdk`）與 [LRCLIB](https://lrclib.net/) 打造。
- 動態計時器在閒置或暫停時會完全停止，僅在動畫轉場期間跑 60 fps。
- 透過 PyInstaller（`.github/workflows/build-windows.yml`）打包後，`settings.json` 與 `cache/` 會存在 `Sotto.exe` 旁邊。
- 主要檔案：`main.py`、`spotify_smtc.py`、`lyrics_client.py`、`settings_store.py`。
- 目前僅支援 Windows；macOS（MediaRemote / AppleScript）與 Linux（MPRIS）尚未實作。

</details>

<sub>Sotto 為獨立開源專案，與 Spotify AB、Apple Inc.、TIDAL Music AS 無關。所有商標均屬原權利人所有。</sub>
