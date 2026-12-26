<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>作業を妨げない、軽やかなデスクトップ歌詞。</p>
  <p><strong><a href="https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe">Windows 版をダウンロード</a></strong></p>
  <p><sub>Windows 10 / 11 対応 · Spotify・Apple Music・TIDAL に対応</sub></p>
  <p><a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <strong>日本語</strong> · <a href="README.ko.md">한국어</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Windows のデスクトップ上に静かに浮かぶ Sotto" width="88%" />
</p>

<br />

## 音楽を、いつも視界のそばに。

ログイン不要。複雑な設定も、重たい常駐ソフトもいりません。  
**Sotto** はデスクトップにそっと浮かび、再生中の曲に合わせてアルバムアートになじむ落ち着いた色合いで同期歌詞を表示します。

- **とても軽快。** 作業中や動画視聴、ゲームの邪魔をせず静かに動作します。
- **滑らかな透明ガラス。** Windows 10・11 で角丸と自然な影を描画し、不透明度を自由に調整できます。
- **お気に入りのプレーヤーに。** **Spotify**、**Apple Music**、**TIDAL** を自動で切り替えて追跡します。
- **リズムとぴったり同期。** タイムライン付きの歌詞を表示し、お使いのパソコン内にローカル保存します。
- **多言語に対応。** **English**・**繁體中文**・**简体中文**・**Español**・**日本語**・**한국어** を設定画面からいつでも切り替えられます。

---

## 2 つの表示スタイル

### 展開表示
前後の行と現在の歌詞を滑らかにスクロール表示します。マウスホイールで歌詞を見返したり、任意の行をクリックしてその位置へジャンプしたりできます。カーソルを重ねると再生操作・タイミング調整・不透明度・固定・設定ボタンが表示されます。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展開表示での滑らかな歌詞スクロール" width="76%" />
</p>

### コンパクトバー
ウィンドウ内をダブルクリックすると、曲名・アーティスト・現在の行・次の行・再生コントロールをひとまとめにしたシンプルなバーに折りたためます。

<p align="center">
  <img src="assets/compact-demo.gif" alt="コンパクトバーでの歌詞切り替え" width="84%" />
</p>

---

## インストール方法

> **Windows 10 / 11**（安定版） · **macOS / Linux**（[Releases にて Beta 版を公開](https://github.com/jacky3520/sotto-popup-lyrics/releases) — テスト中。Linux は `playerctl` が必要です）

1. [**Windows 版をダウンロード**](https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe) をクリックして **`Sotto.exe`** を保存します。
2. **デスクトップ** や **ドキュメント** など、お好きなフォルダーへ移動してください。
3. **`Sotto.exe` をダブルクリック** して起動します。
   - *初回のみ：* 個人開発のアプリのため「Windows によって PC が保護されました」と表示される場合があります。「**詳細情報**」→「**実行**」の順にクリックしてください。
4. **Spotify**・**Apple Music**・**TIDAL** で曲を再生すると、歌詞が自動で表示されます。

インストーラーは不要です。不要になった場合は `Sotto.exe` を削除するだけでアンインストールできます。

---

## 使い方

| 操作 | 方法 |
| :--- | :--- |
| **移動する** | ウィンドウ内の空いている場所をドラッグ |
| **サイズを変える** | 端や角をドラッグ（コンパクトバーは左右の端） |
| **展開 / コンパクト切替** | ウィンドウ内をダブルクリック |
| **再生位置を移動** | 下部のプログレスバーをクリック・ドラッグ、または展開表示で歌詞行をクリック |
| **歌詞をスクロール** | 展開表示でマウスホイールを回す |
| **再生・一時停止・スキップ** | カーソルを合わせる（コンパクトバーでは常時表示） |
| **タイミングを微調整** | 展開表示で `-0.5` または `+0.5` をクリック（中央の数値でリセット） |
| **設定・言語・このアプリについて** | 歯車アイコンをクリック、またはタスクバーのアイコンを右クリック |
| **不透明度を調整** | **設定** のスライダーで調整、または半円アイコンをクリック／`O` キー |
| **常に最前面に表示** | ピンアイコンをクリック |
| **隠す / 終了する** | タスクバー右下（時計の隣）の Sotto アイコンをクリック |

### クリック透過モード
映画やゲームの最中は、**時計の隣の Sotto アイコンを右クリック** して **クリック透過モード** をオンにしてください。歌詞の上にカーソルがあっても背後の操作を妨げません。位置を動かしたいときは同じメニューからオフに戻せます。

### 音楽に合わせて自動起動
Sotto は時計の隣で静かに待機し、Spotify・Apple Music・TIDAL を開くと自動で表示され、閉じると自動で隠れます。

パソコン起動時に自動で立ち上げたい場合は、**時計の隣の Sotto アイコンを右クリック** して **Windows 起動時に自動起動** にチェックを入れてください。

### キーボードショートカット（ウィンドウをクリック後に有効）

| キー | 動作 |
| :--- | :--- |
| `Space` | 再生 / 一時停止 |
| `←` / `→` | 歌詞を `0.5` 秒早める / 遅らせる |
| `R` | タイミング調整をリセット |
| `M` | 展開表示とコンパクトバーを切り替え |
| `O` | 不透明度を切り替え |

---

## プライバシーとライセンス

再生情報はすべてお使いのパソコン内でのみ処理されます。アカウント登録やトラッキングは一切なく、歌詞データベースも内蔵していません。再生時に [LRCLIB](https://lrclib.net/) から歌詞を取得し、ローカルにのみキャッシュします。

ライセンス：[GNU GPL v3](LICENSE)

<details>
<summary><strong>開発者向け情報・ソースからの実行</strong></summary>

<br />

- リポジトリをクローンまたは ZIP を展開し、**`setup.bat`** をダブルクリックすると `.venv` の作成・依存関係のインストール・起動まで自動で完了します。2 回目以降は **`run.bat`** を使用してください。
- **PyQt6**（`WA_TranslucentBackground`）、Windows SMTC（`winsdk`）、[LRCLIB](https://lrclib.net/) で構成されています。
- 待機中や一時停止中はタイマーを完全に停止し、アニメーション時のみ 60 fps で描画します。
- PyInstaller ビルド（`.github/workflows/build-windows.yml`）では、`settings.json` と `cache/` は `Sotto.exe` と同じフォルダーに保存されます。
- 主なファイル：`main.py`、`settings_dialog.py`、`i18n.py`、`spotify_smtc.py`、`player_macos.py`、`player_linux.py`、`lyrics_client.py`、`settings_store.py`。
- macOS（`osascript`）および Linux（`playerctl` / MPRIS）のバックエンドは現在 Beta 版です。

</details>

<sub>Sotto は独立したオープンソースプロジェクトであり、Spotify AB、Apple Inc.、TIDAL Music AS との提携・承認・スポンサー関係はありません。各商標はそれぞれの所有者に帰属します。</sub>
