<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>轻巧简洁的桌面悬浮歌词小工具</p>
  <p><strong><a href="https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe">下载 Windows 版</a></strong></p>
  <p><sub>支持 Windows 10 / 11 · 兼容 Spotify、Apple Music 与 TIDAL</sub></p>
  <p><a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <strong>简体中文</strong> · <a href="README.es.md">Español</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto 桌面半透明悬浮预览" width="88%" />
</p>

<br />

## 产品特色

无需登录账号、免额外配置，也不必安装其他运行环境。  
**Sotto** 会自动识别当前播放的歌曲，实时显示同步歌词，并根据专辑封面切换柔和配色。

- **低资源占用：** 原生界面渲染，后台常驻几乎不消耗性能，办公、观影或游戏均不受影响。
- **自然透明圆角：** 采用逐像素透明绘制，在 Windows 10 与 11 上均无方角或黑边。
- **跨播放器切换：** 支持 **Spotify**、**Apple Music** 与 **TIDAL**，自动追踪正在播放的应用。
- **点击跳转与滚动：** 支持点击或拖动进度条跳转进度，展开模式下也可滚动浏览并点击任意歌词跳转。
- **多语言界面：** 内置 **English**、**繁體中文**、**简体中文**、**Español**、**日本語** 与 **한국어**，可在设置中随时切换。

---

## 显示模式

### 展开模式
同步呈现前后多句歌词，随旋律平滑滚动。支持鼠标滚轮浏览与点击跳转；悬停时显示播放控制、时间微调、透明度、模式切换、置顶与设置按钮。

<p align="center">
  <img src="assets/expanded-demo.gif" alt="展开模式歌词滚动示意" width="76%" />
</p>

### 精简条
双击窗口任意位置即可收折为精简长条，同时显示歌名、歌手、当前歌词、下一句预览与播放控制按钮。

<p align="center">
  <img src="assets/compact-demo.gif" alt="精简条歌词切换示意" width="84%" />
</p>

---

## 安装方法

> **Windows 10 / 11**（稳定版） · **macOS / Linux**（[Releases 提供 Beta 测试版](https://github.com/jacky3520/sotto-popup-lyrics/releases)，Linux 需安装 `playerctl`）

1. 点击 [**下载 Windows 版**](https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe)，获取 **`Sotto.exe`**。
2. 将文件放置于任意文件夹（如“桌面”或“文档”）。
3. **双击 `Sotto.exe`** 即可启动。
   - *首次打开提示：* 若 Windows 弹出“Windows 已保护你的电脑”蓝色提示框，请依次点击“**更多信息**”→“**仍要运行**”。
4. 打开 **Spotify**、**Apple Music** 或 **TIDAL** 播放音乐，歌词即会自动出现。

本软件为免安装单文件版；如需卸载，直接删除 `Sotto.exe` 即可。

---

## 操作说明

| 功能 | 操作方式 |
| :--- | :--- |
| **移动窗口** | 拖动窗口内任意空白区域 |
| **调整尺寸** | 拖动任意边缘或角落（精简条支持拖动左右两侧） |
| **切换展开 / 精简** | 双击窗口任意位置 |
| **跳转播放进度** | 点击或拖动底部进度条，或在展开模式点击任意歌词 |
| **浏览歌词** | 在展开模式下使用鼠标滚轮滚动 |
| **播放 / 暂停 / 切歌** | 鼠标悬停后操作（精简条常驻显示） |
| **微调歌词同步** | 展开模式下点击 `-0.5` 或 `+0.5`（点击中央数值归零） |
| **设置与关于** | 点击齿轮图标，或从任务栏右下角图标右键打开 |
| **调整透明度** | 在**设置**中使用滑块自由调整，或点击半圆图标 / 按 `O` |
| **窗口置顶** | 点击图钉图标 |
| **隐藏 / 退出程序** | 点击任务栏右下角（时钟旁）的 Sotto 图标 |

### 鼠标穿透模式
观影或游戏时，可右键点击**任务栏右下角的 Sotto 图标**，勾选 **鼠标穿透模式**（`Click-Through Lock`）。启用后点击将直接穿透窗口；取消勾选即可恢复操作。

### 开机自动启动
右键点击**任务栏右下角的 Sotto 图标**，勾选 **开机自动启动**。Sotto 会在后台安静待命，打开播放器时自动显示，关闭后自动隐藏。

### 键盘快捷键（点击窗口后生效）

| 按键 | 功能 |
| :--- | :--- |
| `Space` | 播放 / 暂停 |
| `←` / `→` | 歌词提前 / 延后 `0.5s` |
| `R` | 重置同步时间偏移 |
| `M` | 切换展开 / 精简模式 |
| `O` | 循环切换透明度 |

---

## 隐私与授权

所有播放信息仅在本地处理。Sotto 无需登录、不含任何追踪统计，也不内置歌词数据库；歌词在播放时实时向 [LRCLIB](https://lrclib.net/) 查询，并仅缓存于个人设备。

本项目采用 [GNU GPL v3](LICENSE) 授权。

<details>
<summary><strong>开发者信息 / 从源码运行</strong></summary>

<br />

- 下载 ZIP 并解压后，双击 **`setup.bat`** 即可自动创建 `.venv`、安装依赖并启动 Sotto；后续可直接双击 **`run.bat`**。
- 基于原生 **PyQt6**（`WA_TranslucentBackground`）、Windows SMTC（`winsdk`）与 [LRCLIB](https://lrclib.net/) 构建。
- 动态定时器在闲置或暂停时完全停止，仅在动画转场期间以 60 fps 渲染。
- 经 PyInstaller（`.github/workflows/build-windows.yml`）打包后，`settings.json` 与 `cache/` 保存在 `Sotto.exe` 同级目录。
- 主要文件：`main.py`、`spotify_smtc.py`、`player_macos.py`、`player_linux.py`、`lyrics_client.py`、`settings_store.py`、`settings_dialog.py`、`i18n.py`。
- macOS（`osascript`）与 Linux（`playerctl` / MPRIS）后端目前处于 Beta 阶段。

</details>

<sub>Sotto 为独立开源项目，与 Spotify AB、Apple Inc. 及 TIDAL Music AS 无任何关联、赞助或背书关系。所有商标均归其各自所有者所有。</sub>
