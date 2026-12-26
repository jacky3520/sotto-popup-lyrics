<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>輕巧簡潔的桌面浮動歌詞小工具</p>
  <p><strong><a href="https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe">下載 Windows 版</a></strong></p>
  <p><sub>支援 Windows 10 / 11 · 相容 Spotify、Apple Music 與 TIDAL</sub></p>
  <p><a href="README.md">English</a> · <strong>繁體中文</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto 桌面半透明懸浮預覽" width="88%" />
</p>

<br />

## 產品特色

無須登入帳號、免額外設定，也不需安裝其他執行環境。  
**Sotto** 可自動偵測目前播放的曲目，即時顯示同步歌詞，並依據專輯封面套用柔和配色。

- **低資源佔用：** 原生介面渲染，常駐背景幾乎不消耗效能，工作、觀影或遊戲皆不受影響。
- **自然透明圓角：** 採用真正的逐像素透明繪製，在 Windows 10 與 11 上均無方角或黑邊。
- **跨播放器切換：** 支援 **Spotify**、**Apple Music** 與 **TIDAL**，自動追蹤正在播放的應用程式。
- **同步歌詞快取：** 自動擷取時間軸歌詞並儲存於本機，重複播放時可即時顯示。
- **多國語言介面：** 內建 **English**、**繁體中文**、**简体中文**、**Español**、**日本語** 與 **한국어**，可於設定中隨時切換。

---

## 顯示模式

### 展開模式
同步呈現前後多句歌詞，隨旋律平滑捲動。滑鼠移至視窗上方時，會顯示播放控制、時間微調、透明度、模式切換與置頂按鈕。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展開模式歌詞捲動示意" width="76%" />
</p>

### 精簡條
雙擊視窗任意位置即可切換為精簡長條，同時顯示歌名、歌手、目前歌詞、下一句預覽與播放控制按鈕。

<p align="center">
  <img src="assets/compact-demo.gif" alt="精簡條歌詞切換示意" width="84%" />
</p>

---

## 安裝方法

> **Windows 10 / 11**（穩定版） · **macOS / Linux**（[Releases 提供 Beta 測試版](https://github.com/jacky3520/sotto-popup-lyrics/releases)，Linux 需安裝 `playerctl`）

1. 點擊 [**下載 Windows 版**](https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe)，取得 **`Sotto.exe`**。
2. 將檔案放置於任意資料夾（例如「桌面」或「文件」）。
3. **雙擊 `Sotto.exe`** 即可啟動。
   - *首次開啟提示：* 若 Windows 顯示「Windows 已保護您的電腦」藍色視窗，請依序點擊「**其他資訊**」→「**仍要執行**」。
4. 開啟 **Spotify**、**Apple Music** 或 **TIDAL** 播放音樂，歌詞即會自動顯示。

本軟體為免安裝單一執行檔；如需移除，直接刪除 `Sotto.exe` 即可。

---

## 操作說明

| 功能 | 操作方式 |
| :--- | :--- |
| **移動視窗** | 拖曳視窗內任意空白區域 |
| **調整尺寸** | 拖曳任意邊緣或角落（精簡條支援拖曳左右兩側） |
| **切換展開 / 精簡** | 雙擊視窗任意位置 |
| **跳轉播放進度** | 點擊或拖曳底部進度條，或在展開模式點擊任意歌詞 |
| **瀏覽歌詞** | 在展開模式下使用滑鼠滾輪捲動 |
| **播放 / 暫停 / 切歌** | 滑鼠移至視窗上方操作（精簡條常駐顯示） |
| **微調歌詞同步** | 於展開模式點擊 `-0.5` 或 `+0.5`（點擊中央數值可歸零） |
| **設定、語言與關於** | 點擊齒輪圖示，或從工作列右下角圖示右鍵開啟 |
| **調整透明度** | 於**設定**中使用滑桿自由調整，或點擊半圓圖示／按 `O` |
| **視窗置頂** | 點擊圖釘圖示 |
| **隱藏 / 結束程式** | 點擊工作列右下角（時鐘旁）的 Sotto 圖示 |

### 滑鼠穿透模式
觀影或遊戲期間，可對**工作列右下角的 Sotto 圖示按右鍵**，勾選 **滑鼠穿透模式**（`Click-Through Lock`）。啟用後滑鼠點擊將直接穿透視窗；如需重新調整位置，從同一選單取消勾選即可。

### 開機自動啟動
啟用後，Sotto 會常駐於工作列通知區域，於開啟音樂播放器時自動顯示，關閉後自動隱藏：

只需對**工作列右下角的 Sotto 圖示按右鍵**，勾選 **開機時自動啟動** 即可。

### 鍵盤快捷鍵（點擊視窗後生效）

| 按鍵 | 功能 |
| :--- | :--- |
| `Space` | 播放 / 暫停 |
| `←` / `→` | 歌詞提前 / 延後 `0.5s` |
| `R` | 重設同步時間差 |
| `M` | 切換展開 / 精簡模式 |
| `O` | 循環切換透明度 |

---

## 隱私權與授權

所有播放資訊均僅於本機處理。Sotto 不需帳號登入、不含任何追蹤統計，亦不內建歌詞資料庫；歌詞於播放時即時向 [LRCLIB](https://lrclib.net/) 查詢，並僅快取於個人裝置中。

本專案採用 [GNU GPL v3](LICENSE) 授權。

<details>
<summary><strong>開發者資訊 / 從原始碼執行</strong></summary>

<br />

- 下載 ZIP 並解壓縮後，雙擊 **`setup.bat`** 即可自動建立 `.venv`、安裝相依套件並啟動 Sotto；後續可直接雙擊 **`run.bat`**。
- 以原生 **PyQt6**（`WA_TranslucentBackground`）、Windows SMTC（`winsdk`）與 [LRCLIB](https://lrclib.net/) 實作。
- 動態計時器於閒置或暫停時會完全停止，僅於動畫轉場期間以 60 fps 繪製。
- 經 PyInstaller（`.github/workflows/build-windows.yml`）打包後，`settings.json` 與 `cache/` 會儲存於 `Sotto.exe` 同層目錄。
- 主要程式檔案：`main.py`、`spotify_smtc.py`、`lyrics_client.py`、`settings_store.py`。
- macOS（`osascript`）與 Linux（`playerctl` / MPRIS）後端目前處於 Beta 階段。

</details>

<sub>Sotto 為獨立開源專案，與 Spotify AB、Apple Inc. 及 TIDAL Music AS 無任何關聯、贊助或背書關係。所有商標均屬其各自擁有者所有。</sub>
