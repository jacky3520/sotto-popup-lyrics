<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>浮在桌面上的極簡歌詞小工具。</p>
  <p><sub>支援 Windows 10 / 11 的 Spotify、Apple Music 與 TIDAL。</sub></p>
  <p><a href="README.md">English</a> · <strong>繁體中文</strong></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto 浮在桌面上的半透明效果" width="88%" />
</p>

<br />

## 乾淨、輕巧、打開就能用。

免登入、免申請 API Key，也不用忍受吃記憶體又笨重的外掛視窗。  
**Sotto** 會自動偵測你正在播放的歌，即時顯示同步歌詞，並依據專輯封面換上柔和的配色。

- **省資源：** 原生介面打造，平時幾乎不吃 CPU，邊工作邊打遊戲都不影響。
- **真・透明圓角：** 沒有惱人的黑框或方角，在 Windows 10 和 11 上都一樣滑順。
- **多播放器支援：** 支援 **Spotify**、**Apple Music** 與 **TIDAL**，切到哪個就自動跟著哪個。
- **自動同步與快取：** 從 LRCLIB 抓時間軸歌詞，聽過的歌存在本機，下次秒開。

---

## 兩種顯示模式

### 展開模式
一次看前後好幾句歌詞，跟著歌曲順順捲動。滑鼠移過去才會顯示播放控制、時間微調、透明度、縮小與置頂按鈕。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展開模式的歌詞捲動動畫" width="76%" />
</p>

### 精簡條
雙擊視窗就可以收成一條。歌名、歌手、當下歌詞、下一句預覽跟播放按鈕全部都在同一排。

<p align="center">
  <img src="assets/compact-demo.gif" alt="精簡條的歌詞切換動畫" width="84%" />
</p>

---

## 安裝方式

目前支援 **Windows 10 / 11**（macOS 與 Linux 之後再規劃）。

### 方式一：免安裝版（推薦，不用裝 Python）
1. 直接下載 [**`Sotto.exe`**](https://github.com/jacky3520/sotto/releases/latest/download/Sotto.exe)。
2. 點兩下打開，播放音樂就會出現歌詞。*（不用了直接刪掉檔案就好。）*

*（因為沒有花錢買數位簽章，Windows 第一次可能會跳出 SmartScreen 警告，點「**其他資訊 → 仍要執行**」即可。）*

### 方式二：從原始碼執行
1. 點右上角綠色 **Code → Download ZIP** 並解壓縮。
2. 雙擊 **`setup.bat`**，會自動建環境、裝套件並啟動 Sotto。
3. 之後只要雙擊 **`run.bat`** 就能安靜啟動。

---

## 操作說明

| 功能 | 操作方式 |
| :--- | :--- |
| **移動視窗** | 拖曳視窗內任意地方 |
| **調整大小** | 拖曳任意邊緣或角落 *（精簡條拖左右兩側）* |
| **切換展開 / 精簡** | 雙擊視窗任意地方 |
| **暫停 / 切歌** | 滑鼠移上去點選 *（精簡條直接顯示）* |
| **微調歌詞快慢** | 展開模式滑鼠移上去點 `-0.5` / `+0.5` *（點中間秒數歸零）* |
| **調整透明度** | 點半圓圖示，或按 `O` |
| **視窗置頂** | 點圖釘圖示 |
| **隱藏 / 關閉** | 點右下角系統匣圖示（時鐘旁邊） |

### 快捷鍵 *（點一下視窗後可用）*

| 按鍵 | 功能 |
| :--- | :--- |
| `Space` | 播放 / 暫停 |
| `←` / `→` | 歌詞提前 / 延後 `0.5s` |
| `R` | 重設時間差 |
| `M` | 切換展開 / 精簡 |
| `O` | 切換透明度 |

### 開機自動待命
Sotto 可以安靜躲在右下角系統匣，打開 Spotify、Apple Music 或 TIDAL 時**自動跳出來**，關掉播放器就**自動收起來**。

設定方法：
1. 按 `Win + R`，輸入 `shell:startup` 按 Enter。
2. 在裡面新增捷徑，目標填 `Sotto.exe --follow-spotify`（原始碼版則填 `.venv\Scripts\pythonw.exe "<資料夾>\main.py" --follow-spotify`）。

看影片或玩遊戲怕誤觸，可以對**系統匣圖示按右鍵 → Click-Through Lock** 開啟滑鼠穿透；要調位置時再取消勾選就好。

---

## 之後的計畫

- **macOS / Linux：** 目前仰賴 Windows 內建的媒體控制介面，未來若有需求或有興趣的朋友歡迎一起貢獻移植。

---

<details>
<summary><strong>開發者資訊</strong></summary>

<br />

- 使用原生 **PyQt6** 與 `WA_TranslucentBackground` 做出 Windows 10 / 11 都可用的真透明圓角視窗。
- 透過 Windows System Media Transport Controls（`winsdk`）讀取播放狀態，並自動優先追蹤正在播放的播放器。
- 從 [LRCLIB](https://lrclib.net/) 抓時間軸 `.lrc` 歌詞，快取在本機 `cache/`（已列入 `.gitignore`）。
- 計時器只有在動畫轉場時跑 60 fps，暫停或閒置時完全停止。
- 打包成 `Sotto.exe` 後，`settings.json` 與 `cache/` 會直接存在執行檔旁邊。
- 主要檔案：`main.py`、`spotify_smtc.py`、`lyrics_client.py`、`settings_store.py`。

</details>

---

## 隱私與授權

你的聽歌紀錄不會上傳到任何地方。Sotto 不用登入、沒有追蹤，也不內建歌詞庫；歌詞是播放時直接向 [LRCLIB](https://lrclib.net/) 查詢並只存在你的電腦裡。

本專案採用 [GNU GPL v3](LICENSE) 授權。

<sub>Sotto 為獨立開源專案，與 Spotify AB、Apple Inc.、TIDAL Music AS 無關。所有商標均屬原權利人所有。</sub>
