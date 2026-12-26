<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>讓歌詞，安靜地浮在你的螢幕上。</p>
  <p><sub>靈感源自義大利音樂術語 <em>sotto voce</em> —— 輕聲、低語、不打擾。支援 Windows 10 / 11 上的 Spotify、Apple Music 與 TIDAL。</sub></p>
  <p><a href="README.md">English</a> · <strong>繁體中文</strong></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto 半透明懸浮於桌面桌布上" width="88%" />
</p>

<br />

## 音樂，就在眼前。

不必登入帳號，不必申請 API Key，也不必忍受厚重吃資源的視窗。  
**Sotto** 靜靜地停留在桌面一角，跟著你正在播放的歌曲逐句流動，並悄悄擷取專輯封面色調，融進你的畫面裡。

- **極致輕巧。** 幾乎不佔系統資源，陪你工作、看片或打遊戲都不卡頓。
- **真正融入桌面。** 滑順抗鋸齒的圓角玻璃，在 Windows 10 與 11 上都沒有醜陋方角。
- **跨播放器自動切換。** 同時支援 **Spotify**、**Apple Music** 與 **TIDAL**，播放哪個就跟哪個。
- **精準同步。** 自動抓下時間軸歌詞並快取在本機，下次播放瞬間顯示。

---

## 兩種姿態，隨你切換。

### 展開檢視（Expanded）
上一句、這一句、下一句，隨著旋律柔順滾動。滑鼠移上去才會浮現播放控制、時間微調、透明度、精簡切換與釘選按鈕。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展開檢視的流暢滾動歌詞動畫" width="76%" />
</p>

### 精簡條（Compact）
雙擊視窗任意位置，立即收折成一條俐落的懸浮長條。歌名、歌手、目前歌詞、下一句預覽與播放控制，一眼看清。

<p align="center">
  <img src="assets/compact-demo.gif" alt="精簡條的歌詞柔和切換動畫" width="84%" />
</p>

---

## 一分鐘開始使用。

目前支援 **Windows 10 / 11**（macOS 與 Linux 尚在規劃中）。

1. **下載專案** — 點擊右上角綠色的 **Code → Download ZIP**，解壓縮到任意資料夾。
2. **雙擊 `setup.bat`** — 它會自動幫你建好環境、安裝套件並直接啟動 **Sotto**。（若電腦還沒安裝 Python，會自動開啟官方下載頁；安裝時請勾選 **Add python.exe to PATH**。）
3. **播放音樂** — 打開 Spotify、Apple Music 或 TIDAL，歌詞就會自動浮現。

之後只要雙擊 **`run.bat`** 即可安靜啟動，不會跳出黑色指令視窗。

*(如果你是偏好不用指令、直接開單一執行檔的使用者，也可以留意 [Releases](https://github.com/jacky3520/sotto/releases) 頁面之後釋出的 `Sotto.exe`。)*

---

## 直覺好操作。

| 想做的事 | 方式 |
| :--- | :--- |
| **移動位置** | 拖曳視窗內任意空白處 |
| **調整大小** | 拖曳任意邊緣或角落 *（精簡模式可拖曳左右兩側）* |
| **切換展開 / 精簡** | 雙擊視窗任意位置 |
| **暫停或切歌** | 滑鼠移至視窗上方 *（精簡模式常駐顯示）* |
| **微調歌詞時間** | 展開模式下點選 `-0.5` / `+0.5` *（點中間秒數可歸零）* |
| **調整透明度** | 點選半圓圖示，或按 `O` |
| **視窗置頂** | 點選圖釘圖示 |
| **隱藏或完全結束** | 點擊右下角系統匣圖示（時鐘旁） |

### 鍵盤快捷鍵 *（點選視窗後有效）*

| 按鍵 | 功能 |
| :--- | :--- |
| `Space` | 播放 / 暫停 |
| `←` / `→` | 歌詞提前 / 延後 `0.5s` |
| `R` | 重設時間微調 |
| `M` | 切換展開 / 精簡模式 |
| `O` | 循環切換透明度 |

### 跟著音樂一起出現。
**Sotto** 可以安靜待在系統匣裡，當你打開 Spotify、Apple Music 或 TIDAL 時**自動浮現**，關閉播放器後**自動收起**。

想在開機時自動待命：
1. 按下 `Win + R`，輸入 `shell:startup` 後按 **Enter**。
2. 在資料夾內按右鍵 → **新增 → 捷徑**。
3. 將目標設為 `".venv\Scripts\pythonw.exe" "<資料夾>\main.py" --follow-spotify`。

玩遊戲或看電影時，可在右下角**系統匣圖示按右鍵 → Click-Through Lock**，讓滑鼠點擊直接穿透視窗；隨時從系統匣取消勾選即可恢復操作。

---

## 未來規劃

- **Windows 單一執行檔 (`Sotto.exe`)**：已備妥 GitHub Actions 自動打包流程，下載即用免裝 Python。
- **macOS / Linux 支援**：目前僅支援 Windows（使用系統原生媒體介面）；未來可透過 macOS MediaRemote / AppleScript 與 Linux MPRIS 延伸支援。歡迎有興趣的開發者一起參與！

---

<details>
<summary><strong>給開發者與好奇的朋友</strong></summary>

<br />

- 以原生 **PyQt6** 打造，透過 `WA_TranslucentBackground` 實現真正的逐像素透明圓角，解決 Windows 10 常見的黑邊 / 方角問題。
- 使用 Windows System Media Transport Controls（`winsdk`）讀取目前播放資訊，並自動優先追蹤「正在播放」的支援播放器。
- 透過 [LRCLIB](https://lrclib.net/) 抓取時間軸 `.lrc` 歌詞並快取於本機 `cache/`（已加入 `.gitignore`）。
- 動態調整計時器：僅在轉場動畫期間以 60 fps 繪製，暫停或閒置時完全停止。
- 主要檔案：`main.py`（介面與動畫）、`spotify_smtc.py`（多播放器偵測）、`lyrics_client.py`（歌詞抓取與快取）、`settings_store.py`（視窗偏好儲存）。

</details>

---

## 隱私與授權

你的聽歌紀錄完全留在自己的電腦裡。Sotto 不需要登入、不含追蹤分析，也不內建任何音樂或歌詞資料庫；所有歌詞皆即時向 [LRCLIB](https://lrclib.net/) 查詢並僅存於你的本機裝置。

本專案原始碼採用 [MIT License](LICENSE)。請留意 `PyQt6` 本身採用 GPL v3（或商業授權），若未來散布內含 PyQt6 的打包執行檔，請留意其授權條款。

<sub>Sotto 為獨立開源專案，與 Spotify AB、Apple Inc. 或 TIDAL Music AS 無任何關聯、贊助或背書關係。所有商標均屬其各自擁有者所有。</sub>
