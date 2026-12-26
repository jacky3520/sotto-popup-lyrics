"""Spotify Pop-up Lyrics — native PyQt6 translucent floating widget.

Designed with true per-pixel alpha rounded corners (WS_EX_LAYERED via
WA_TranslucentBackground), soft multi-layer shadow, restrained album-art
material tint, expo-out lyric transitions, and near-zero idle CPU usage.
"""

from __future__ import annotations

import colorsys
import ctypes
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from PyQt6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QThread,
    QTimer,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from i18n import LANG_LABELS, detect_default_language, tr
from lyrics_client import clear_cache, fetch_lyrics
from settings_dialog import SettingsDialog, build_dithered_wash_image, build_soft_shadow_pixmap
from settings_store import load_settings, save_settings

if sys.platform == "win32":
    from spotify_smtc import SpotifySMTC as MediaBackend
elif sys.platform == "darwin":
    from player_macos import MacOSPlayer as MediaBackend
else:
    from player_linux import LinuxPlayer as MediaBackend

# ---------------------------------------------------------------------------
# Design tokens (smoked obsidian glass + warm champagne default accent)
# ---------------------------------------------------------------------------
SHADOW_PAD = 28
CARD_RADIUS_EXPANDED = 20.0
CARD_RADIUS_COMPACT = 18.0
OPACITY_PRESETS = (0.78, 0.90, 0.62, 0.44)
MIN_OPACITY = 0.10
MAX_OPACITY = 1.00
FONT_SCALES = (0.88, 1.0, 1.16)
DEFAULT_ACCENT = QColor(232, 213, 181)  # Warm champagne ivory


def _format_time(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60}:{s % 60:02d}"

if sys.platform == "win32":
    FONT_FAMILIES = [
        "Segoe UI Variable Text",
        "Segoe UI",
        "Microsoft JhengHei UI",
        "Microsoft YaHei UI",
        "Yu Gothic UI",
        "Meiryo UI",
        "Malgun Gothic",
    ]
elif sys.platform == "darwin":
    FONT_FAMILIES = [
        "SF Pro Display",
        "SF Pro Text",
        "Helvetica Neue",
        "PingFang TC",
        "PingFang SC",
        "Hiragino Sans",
        "Apple SD Gothic Neo",
    ]
else:
    FONT_FAMILIES = [
        "Inter",
        "Noto Sans",
        "Noto Sans CJK TC",
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "Noto Sans CJK KR",
        "DejaVu Sans",
    ]
COMPACT_HEIGHT = 96 + SHADOW_PAD * 2


def _make_font(size_px: float, weight: QFont.Weight) -> QFont:
    f = QFont()
    f.setFamilies(FONT_FAMILIES)
    f.setPixelSize(int(round(size_px)))
    f.setWeight(weight)
    f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return f


def _strip_spotify_badge(src: QImage) -> QImage:
    """Trim Spotify SMTC's transparent side margins and bottom logo footer."""
    if src.isNull() or not src.hasAlphaChannel():
        return src
    w, h = src.width(), src.height()
    if w < 40 or h < 40:
        return src

    # Find the horizontal gap separating the album art from the bottom badge
    content_bottom = h
    start_scan = int(h * 0.62)
    sample_xs = range(0, w, max(1, w // 24))
    for y in range(start_scan, h):
        if all(src.pixelColor(x, y).alpha() < 20 for x in sample_xs):
            content_bottom = y
            break

    # Trim transparent margins within [0, content_bottom)
    top, bottom, left, right = content_bottom, 0, w, 0
    step = max(1, min(w, content_bottom) // 64)
    for y in range(0, content_bottom, step):
        for x in range(0, w, step):
            if src.pixelColor(x, y).alpha() > 24:
                if y < top:
                    top = y
                if y > bottom:
                    bottom = y
                if x < left:
                    left = x
                if x > right:
                    right = x

    if right <= left + 16 or bottom <= top + 16:
        return src

    # Refine exact 1px border inside found rough box
    while left < right and all(src.pixelColor(left, y).alpha() < 24 for y in range(top, bottom + 1, max(1, (bottom - top) // 16))):
        left += 1
    while right > left and all(src.pixelColor(right, y).alpha() < 24 for y in range(top, bottom + 1, max(1, (bottom - top) // 16))):
        right -= 1
    while top < bottom and all(src.pixelColor(x, top).alpha() < 24 for x in range(left, right + 1, max(1, (right - left) // 16))):
        top += 1
    while bottom > top and all(src.pixelColor(x, bottom).alpha() < 24 for x in range(left, right + 1, max(1, (right - left) // 16))):
        bottom -= 1

    # Shave 1px inset to avoid soft anti-aliased transparent edge bleed
    inset = 1 if (right - left > 20 and bottom - top > 20) else 0
    return src.copy(left + inset, top + inset, (right - left + 1) - inset * 2, (bottom - top + 1) - inset * 2)


def _extract_harmonized_accent(image: QImage) -> QColor:
    """Sample album art and return a calm, desaturated material tint."""
    if image.isNull():
        return DEFAULT_ACCENT
    clean = _strip_spotify_badge(image)
    small = clean.scaled(24, 24, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation)
    best_score = -1.0
    best_hsv = (0.11, 0.22, 0.91)  # champagne fallback
    for y in range(small.height()):
        for x in range(small.width()):
            c = small.pixelColor(x, y)
            if c.alpha() < 200:
                continue
            r, g, b = c.redF(), c.greenF(), c.blueF()
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            # Favor mid-bright saturated hues, skip pure grey/black/white
            score = s * (1.0 - abs(v - 0.62)) * (0.4 + 0.6 * v)
            if score > best_score and v > 0.22 and s > 0.14:
                best_score = score
                best_hsv = (h, s, v)
    h, s, v = best_hsv
    # Clamp saturation & brightness for calm obsidian glass harmony (never neon)
    clamped_s = max(0.20, min(0.42, s * 0.72))
    clamped_v = max(0.80, min(0.93, max(v, 0.84)))
    rr, gg, bb = colorsys.hsv_to_rgb(h, clamped_s, clamped_v)
    return QColor(int(rr * 255), int(gg * 255), int(bb * 255))


def _rounded_pixmap(src: QImage, size_px: int, dpr: float, radius_px: float) -> QPixmap:
    """Crop-fill square album art into a crisp HiDPI rounded QPixmap."""
    clean = _strip_spotify_badge(src)
    px = int(round(size_px * dpr))
    out = QPixmap(px, px)
    out.setDevicePixelRatio(dpr)
    out.fill(Qt.GlobalColor.transparent)

    # Center-crop source to square
    sw, sh = clean.width(), clean.height()
    side = min(sw, sh)
    sx = (sw - side) // 2
    sy = (sh - side) // 2
    cropped = clean.copy(sx, sy, side, side).scaled(
        px, px, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    cropped.setDevicePixelRatio(dpr)

    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size_px, size_px), radius_px, radius_px)
    p.setClipPath(path)
    p.drawImage(QRectF(0, 0, size_px, size_px), cropped)
    p.setClipping(False)
    # Hairline inner rim
    p.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
    p.drawRoundedRect(QRectF(0.5, 0.5, size_px - 1, size_px - 1), radius_px, radius_px)
    p.end()
    return out


def _expo_out(t: float) -> float:
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def _set_click_through(hwnd: int, enabled: bool) -> None:
    """Toggle WS_EX_TRANSPARENT on Windows so mouse clicks pass through when locked."""
    if sys.platform != "win32":
        return
    try:
        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_LAYERED = 0x00080000
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enabled:
            style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            style = (style & ~WS_EX_TRANSPARENT) | WS_EX_LAYERED
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    except Exception:
        pass


_RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE_NAME = "Sotto"


def _legacy_startup_lnk() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "Spotify Pop-up Lyrics.lnk"


def _startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --follow-spotify'
    py_exe = Path(sys.executable)
    pythonw = py_exe.with_name("pythonw.exe")
    runner = pythonw if pythonw.exists() else py_exe
    script = Path(__file__).resolve()
    return f'"{runner}" "{script}" --follow-spotify'


def _is_startup_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, _RUN_VALUE_NAME)
            if val:
                return True
    except OSError:
        pass
    return _legacy_startup_lnk().exists()


def _set_startup_enabled(enabled: bool) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, _RUN_VALUE_NAME, 0, winreg.REG_SZ, _startup_command())
            else:
                try:
                    winreg.DeleteValue(key, _RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        # Clean up legacy Startup folder shortcut when toggling so state stays single-source
        lnk = _legacy_startup_lnk()
        if lnk.exists():
            try:
                lnk.unlink()
            except OSError:
                pass
        return enabled
    except OSError:
        return _is_startup_enabled()


def _make_tray_icon(accent: QColor) -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(QColor(18, 19, 24, 240))
    p.setPen(QPen(QColor(255, 255, 255, 45), 2.5))
    p.drawRoundedRect(QRectF(4, 4, 56, 56), 16, 16)
    p.setPen(QPen(accent, 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(18, 22), QPointF(46, 22))
    p.setPen(QPen(QColor(255, 255, 255, 230), 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(18, 34), QPointF(40, 34))
    p.setPen(QPen(QColor(255, 255, 255, 110), 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(18, 46), QPointF(32, 46))
    p.end()
    return QIcon(pm)


# ---------------------------------------------------------------------------
# Background SMTC Poller (keeps WinRT off the GUI thread)
# ---------------------------------------------------------------------------
class SMTCWorker(QThread):
    state_ready = pyqtSignal(dict)

    def __init__(self) -> None:
        super().__init__()
        self._running = True
        self._pending_action: Optional[str] = None
        self._pending_seek: Optional[float] = None
        self._is_active = False
        self._is_playing = False

    def request_action(self, action: str) -> None:
        self._pending_action = action

    def request_seek(self, position_sec: float) -> None:
        self._pending_seek = max(0.0, float(position_sec))

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:
        smtc = MediaBackend()
        try:
            while self._running:
                if self._pending_seek is not None:
                    pos = self._pending_seek
                    self._pending_seek = None
                    smtc.seek(pos)
                    time.sleep(0.08)

                if self._pending_action:
                    act = self._pending_action
                    self._pending_action = None
                    smtc.media_action(act)
                    # Brief pause so Spotify updates its state
                    time.sleep(0.12)

                state = smtc.get_state()
                self._is_active = bool(state.get("active"))
                self._is_playing = bool(state.get("is_playing"))
                self.state_ready.emit(state)

                # Adaptive polling: calm CPU usage when paused or closed
                if not self._is_active:
                    sleep_ms = 1400
                elif not self._is_playing:
                    sleep_ms = 900
                else:
                    sleep_ms = 420

                steps = max(1, sleep_ms // 60)
                for _ in range(steps):
                    if not self._running or self._pending_action or self._pending_seek is not None:
                        break
                    time.sleep(0.06)
        finally:
            smtc.close()


# ---------------------------------------------------------------------------
# Hover Control Hit-Boxes
# ---------------------------------------------------------------------------
@dataclass
class ControlButton:
    id: str
    rect: QRectF
    tooltip: str
    label: str = ""
    active: bool = False


# ---------------------------------------------------------------------------
# Main Floating Glass Widget
# ---------------------------------------------------------------------------
class LyricsWidget(QWidget):
    lyrics_loaded = pyqtSignal(str, dict)

    def __init__(self, start_hidden_until_spotify: bool = False) -> None:
        super().__init__()
        self._settings = load_settings()
        saved_lang = str(self._settings.get("language") or "")
        self._lang = saved_lang if saved_lang in LANG_LABELS else detect_default_language()
        self._opacity_idx = int(self._settings.get("opacity_idx", 0)) % len(OPACITY_PRESETS)
        raw_op = self._settings.get("opacity")
        if isinstance(raw_op, (int, float)) and 10 <= raw_op <= 100:
            self._opacity = max(MIN_OPACITY, min(MAX_OPACITY, float(raw_op) / 100.0))
        else:
            self._opacity = OPACITY_PRESETS[self._opacity_idx]
        self._font_size_idx = max(0, min(len(FONT_SCALES) - 1, int(self._settings.get("font_size_idx", 1))))
        self._compact = bool(self._settings.get("compact", False))
        self._on_top = bool(self._settings.get("on_top", True))
        self._follow_spotify = bool(self._settings.get("follow_spotify", True))
        self._start_hidden = start_hidden_until_spotify
        self._user_hidden = False
        self._spotify_gone_since: Optional[float] = None
        self._click_through = False
        self._settings_dlg: Optional[SettingsDialog] = None
        self._expanded_size = (
            max(340, int(self._settings.get("width", 410))),
            max(200, int(self._settings.get("height", 300))),
        )
        self._compact_width = max(360, int(self._settings.get("compact_width", 460)))

        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self._on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setWindowTitle("Sotto")

        # Playback state
        self._active = False
        self._is_playing = False
        self._player = "Music"
        self._track_key: Optional[str] = None
        self._title = tr(self._lang, "waiting_title")
        self._artist = tr(self._lang, "waiting_artist")
        self._duration = 0.0
        self._base_pos = 0.0
        self._base_mono = time.monotonic()
        self._sync_offset = 0.0

        # Media & lyrics
        self._art_image: Optional[QImage] = None
        self._art_pixmap: Optional[QPixmap] = None
        self._art_pixmap_size: int = 0
        self._accent = QColor(DEFAULT_ACCENT)
        self._lyrics: Optional[dict[str, Any]] = None
        self._lyrics_loading = False
        self._line_idx = -1
        self._plain_scroll_y = 0.0

        # Animation state
        self._scroll_y = 0.0
        self._scroll_from = 0.0
        self._scroll_to = 0.0
        self._scroll_anim_start = 0.0
        self._scroll_anim_dur = 0.52
        self._scroll_animating = False

        # Compact mode lyric crossfade state
        self._compact_prev_line = ""
        self._compact_prev_next = ""
        self._compact_trans_start = 0.0
        self._compact_trans_dur = 0.42
        self._compact_trans_animating = False
        self._compact_line_change_mono = time.monotonic()
        self._compact_marquee_active = False

        self._hover = False
        self._hover_alpha = 0.0
        self._hover_btn_id: Optional[str] = None
        self._pressed_btn_id: Optional[str] = None

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_anim)

        # Interaction state
        self._dragging = False
        self._resizing = False
        self._seeking = False
        self._hover_progress = False
        self._hover_progress_x = 0.0
        self._hover_lyric_idx = -1
        self._manual_scroll_until = 0.0
        self._tooltip_text = ""
        self._tooltip_anchor = QPointF()
        self._tooltip_visible = False
        self._tooltip_timer = QTimer(self)
        self._tooltip_timer.setSingleShot(True)
        self._tooltip_timer.timeout.connect(self._show_tooltip_now)
        self._resize_edges: tuple[bool, bool, bool, bool] = (False, False, False, False)
        self._drag_offset = QPoint()
        self._resize_start_pos = QPoint()
        self._resize_start_geo = QRect()

        # Reusable offscreen buffers for feathered lyrics & seamless shadow/wash caches
        self._lyrics_buf: Optional[QPixmap] = None
        self._lyrics_buf_size = (0, 0)
        self._compact_line_buf: Optional[QPixmap] = None
        self._compact_line_buf_size = (0, 0)
        self._shadow_cache: Optional[QPixmap] = None
        self._shadow_cache_key: Optional[tuple[int, int, float, float]] = None
        self._wash_cache: Optional[QImage] = None
        self._wash_cache_key: Optional[tuple[int, int, int, int]] = None

        # Fonts
        self._font_title = _make_font(13.5, QFont.Weight.DemiBold)
        self._font_artist = _make_font(11.5, QFont.Weight.Normal)
        self._font_meta_sm = _make_font(10.5, QFont.Weight.Medium)
        self._font_status = _make_font(13.0, QFont.Weight.Normal)
        self._font_tooltip = _make_font(11.0, QFont.Weight.Medium)
        self._rebuild_lyric_fonts()
        self._font_meta_sm = _make_font(10.5, QFont.Weight.Medium)
        self._font_status = _make_font(13.0, QFont.Weight.Normal)

        # Control buttons (populated on layout)
        self._top_buttons: list[ControlButton] = []
        self._bottom_buttons: list[ControlButton] = []

        # Async lyrics worker
        self._executor = ThreadPoolExecutor(max_workers=1)
        self.lyrics_loaded.connect(self._on_lyrics_loaded)

        # Lightweight tick timer (adapts interval: 16ms when animating, 120ms steady, stopped when idle)
        self._tick_timer = QTimer(self)
        self._tick_timer.timeout.connect(self._on_tick)

        # Initial geometry
        self._apply_window_size()
        self._restore_position()

        # System tray
        self._setup_tray()

        # Start SMTC worker thread
        self._worker = SMTCWorker()
        self._worker.state_ready.connect(self._on_smtc_state)
        self._worker.start()

    # ------------------------------------------------------------------
    # Geometry & Tray
    # ------------------------------------------------------------------
    def _card_rect(self) -> QRectF:
        return QRectF(
            SHADOW_PAD,
            SHADOW_PAD,
            self.width() - SHADOW_PAD * 2,
            self.height() - SHADOW_PAD * 2,
        )

    def _card_radius(self) -> float:
        return CARD_RADIUS_COMPACT if self._compact else CARD_RADIUS_EXPANDED

    def _apply_window_size(self) -> None:
        if self._compact:
            self.resize(self._compact_width + SHADOW_PAD * 2, COMPACT_HEIGHT)
        else:
            w, h = self._expanded_size
            self.resize(w + SHADOW_PAD * 2, h + SHADOW_PAD * 2)
        self._update_button_layout()

    def _restore_position(self) -> None:
        screen = QGuiApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)
        sx = self._settings.get("x")
        sy = self._settings.get("y")
        if isinstance(sx, int) and isinstance(sy, int):
            # Ensure window is still on-screen
            if geo.left() - 60 <= sx <= geo.right() - 80 and geo.top() - 40 <= sy <= geo.bottom() - 80:
                self.move(sx, sy)
                return
        # Default: bottom-left-center floating neatly above taskbar
        x = geo.left() + 48
        y = geo.bottom() - self.height() - 44
        self.move(x, y)

    def _rebuild_lyric_fonts(self) -> None:
        s = FONT_SCALES[self._font_size_idx]
        self._font_lyric_active = _make_font(18.5 * s, QFont.Weight.Bold)
        self._font_lyric_near = _make_font(14.5 * s, QFont.Weight.Medium)
        self._font_lyric_far = _make_font(13.5 * s, QFont.Weight.Normal)
        self._font_lyric_compact = _make_font(15.5 * s, QFont.Weight.DemiBold)
        self._font_compact_next = _make_font(12.5 * s, QFont.Weight.Normal)

    def _save_state(self) -> None:
        self._settings.update(
            {
                "x": self.x(),
                "y": self.y(),
                "width": self._expanded_size[0],
                "height": self._expanded_size[1],
                "compact": self._compact,
                "compact_width": self._compact_width,
                "opacity_idx": self._opacity_idx,
                "opacity": int(round(self._opacity * 100)),
                "font_size_idx": self._font_size_idx,
                "on_top": self._on_top,
                "follow_spotify": self._follow_spotify,
                "language": self._lang,
            }
        )
        save_settings(self._settings)

    def _setup_tray(self) -> None:
        self._tray = QSystemTrayIcon(_make_tray_icon(self._accent), self)
        self._tray.setToolTip("Sotto")

        menu = QMenu()
        self._act_show = QAction("", self)
        self._act_show.triggered.connect(self._toggle_visible)
        menu.addAction(self._act_show)

        self._act_follow = QAction("", self, checkable=True, checked=self._follow_spotify)
        self._act_follow.triggered.connect(self._toggle_follow_spotify)
        menu.addAction(self._act_follow)

        self._act_startup: Optional[QAction] = None
        if sys.platform == "win32":
            self._act_startup = QAction("", self, checkable=True, checked=_is_startup_enabled())
            self._act_startup.triggered.connect(self._toggle_startup)
            menu.addAction(self._act_startup)

        self._act_compact = QAction("", self, checkable=True, checked=self._compact)
        self._act_compact.triggered.connect(self._toggle_compact)
        menu.addAction(self._act_compact)

        self._act_ontop = QAction("", self, checkable=True, checked=self._on_top)
        self._act_ontop.triggered.connect(self._toggle_on_top)
        menu.addAction(self._act_ontop)

        self._act_lock = QAction("", self, checkable=True, checked=False)
        self._act_lock.triggered.connect(self._toggle_click_through)
        menu.addAction(self._act_lock)

        menu.addSeparator()
        self._act_settings = QAction("", self)
        self._act_settings.triggered.connect(self.open_settings)
        menu.addAction(self._act_settings)

        self._act_reset = QAction("", self)
        self._act_reset.triggered.connect(self._reset_position)
        menu.addAction(self._act_reset)

        self._act_quit = QAction("", self)
        self._act_quit.triggered.connect(self._quit_app)
        menu.addAction(self._act_quit)

        self._retranslate_tray()
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

    def _retranslate_tray(self) -> None:
        L = self._lang
        show_key = "menu_hide" if self.isVisible() else "menu_show"
        self._act_show.setText(tr(L, show_key))
        self._act_follow.setText(tr(L, "menu_follow"))
        if self._act_startup is not None:
            self._act_startup.setText(tr(L, "menu_startup"))
        self._act_compact.setText(tr(L, "menu_compact"))
        self._act_ontop.setText(tr(L, "menu_ontop"))
        self._act_lock.setText(tr(L, "menu_lock"))
        self._act_settings.setText(tr(L, "menu_settings"))
        self._act_reset.setText(tr(L, "menu_reset_pos"))
        self._act_quit.setText(tr(L, "menu_quit"))

    def set_language(self, lang: str) -> None:
        if lang not in LANG_LABELS:
            return
        self._lang = lang
        if not self._active:
            self._title = tr(lang, "waiting_title")
            self._artist = tr(lang, "waiting_artist")
        self._retranslate_tray()
        self._update_button_layout()
        self._save_state()
        self.update()

    def set_opacity(self, value: float, save: bool = True) -> None:
        clamped = max(MIN_OPACITY, min(MAX_OPACITY, float(value)))
        self._opacity = clamped
        for i, preset in enumerate(OPACITY_PRESETS):
            if abs(preset - clamped) < 0.006:
                self._opacity_idx = i
                break
        if save:
            self._save_state()
        self.update()

    def set_opacity_idx(self, idx: int) -> None:
        self._opacity_idx = idx % len(OPACITY_PRESETS)
        self.set_opacity(OPACITY_PRESETS[self._opacity_idx], save=True)
        if self._settings_dlg is not None and self._settings_dlg.isVisible():
            self._settings_dlg.sync_from_controller()

    def set_font_size_idx(self, idx: int) -> None:
        self._font_size_idx = max(0, min(len(FONT_SCALES) - 1, idx))
        self._rebuild_lyric_fonts()
        self._recompute_scroll_target(immediate=True)
        self._save_state()
        self.update()

    def _is_startup_checked(self) -> bool:
        return _is_startup_enabled()

    def _set_startup_from_dialog(self, enabled: bool) -> None:
        actual = _set_startup_enabled(enabled)
        if self._act_startup is not None:
            self._act_startup.setChecked(actual)

    def open_settings(self) -> None:
        if self._settings_dlg is None:
            self._settings_dlg = SettingsDialog(self)
        else:
            self._settings_dlg.sync_from_controller()
        # Center near the lyrics card while keeping on screen
        screen = QGuiApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)
        dx = self.x() + (self.width() - self._settings_dlg.width()) // 2
        dy = self.y() + (self.height() - self._settings_dlg.height()) // 2
        dx = max(geo.left() + 8, min(geo.right() - self._settings_dlg.width() - 8, dx))
        dy = max(geo.top() + 8, min(geo.bottom() - self._settings_dlg.height() - 8, dy))
        self._settings_dlg.move(dx, dy)
        self._settings_dlg.show()
        self._settings_dlg.raise_()
        self._settings_dlg.activateWindow()

    def clear_lyrics_cache(self) -> int:
        return clear_cache()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._toggle_visible()

    def _toggle_follow_spotify(self) -> None:
        self._follow_spotify = not self._follow_spotify
        self._act_follow.setChecked(self._follow_spotify)
        self._save_state()

    def _toggle_startup(self) -> None:
        desired = self._act_startup.isChecked()
        actual = _set_startup_enabled(desired)
        self._act_startup.setChecked(actual)

    def _toggle_visible(self) -> None:
        if self.isVisible():
            self._user_hidden = True
            self.hide()
            self._act_show.setText(tr(self._lang, "menu_show"))
            self._stop_tick()
        else:
            self._user_hidden = False
            self.show()
            self.raise_()
            self._act_show.setText(tr(self._lang, "menu_hide"))
            self._ensure_tick()

    def _toggle_compact(self) -> None:
        # Anchor top-left of card while switching height
        self._compact = not self._compact
        self._act_compact.setChecked(self._compact)
        self._apply_window_size()
        self._scroll_animating = False
        self._recompute_scroll_target(immediate=True)
        self._save_state()
        self.update()

    def _toggle_on_top(self) -> None:
        self._on_top = not self._on_top
        self._act_ontop.setChecked(self._on_top)
        was_visible = self.isVisible()
        pos = self.pos()
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self._on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.move(pos)
        if was_visible:
            self.show()
        if self._click_through:
            _set_click_through(int(self.winId()), True)
        self._update_button_layout()
        self._save_state()
        self.update()

    def _toggle_click_through(self) -> None:
        self._click_through = not self._click_through
        self._act_lock.setChecked(self._click_through)
        if sys.platform == "win32":
            _set_click_through(int(self.winId()), self._click_through)
        else:
            was_visible = self.isVisible()
            pos = self.pos()
            self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, self._click_through)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            self.move(pos)
            if was_visible:
                self.show()
        if self._click_through:
            self._hover = False
            self._animate_hover(0.0)

    def _cycle_opacity(self) -> None:
        # Advance to the next preset cleanly even if the slider is on a custom value
        cur_pct = self._opacity
        best = min(range(len(OPACITY_PRESETS)), key=lambda i: abs(OPACITY_PRESETS[i] - cur_pct))
        self._opacity_idx = (best + 1) % len(OPACITY_PRESETS)
        self.set_opacity(OPACITY_PRESETS[self._opacity_idx], save=True)
        if self._settings_dlg is not None and self._settings_dlg.isVisible():
            self._settings_dlg.sync_from_controller()

    def _reset_position(self) -> None:
        self._settings["x"] = None
        self._settings["y"] = None
        if self._click_through:
            self._toggle_click_through()
        self._restore_position()
        self.show()
        self.raise_()
        self._save_state()

    def _quit_app(self) -> None:
        self._save_state()
        if self._settings_dlg is not None:
            self._settings_dlg.close()
        self._stop_tick()
        self._worker.stop()
        self._worker.wait(1200)
        self._executor.shutdown(wait=False, cancel_futures=True)
        self._tray.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        self._save_state()
        event.accept()

    # ------------------------------------------------------------------
    # Button layout
    # ------------------------------------------------------------------
    def _update_button_layout(self) -> None:
        cr = self._card_rect()
        btn_s = 24.0
        gap = 3.0

        # Top-right window controls
        L = self._lang
        pin_tip = tr(L, "tip_pin_on" if self._on_top else "tip_pin_off")
        close_tip = tr(L, "tip_close_hide" if self._follow_spotify else "tip_close_quit")
        if self._compact:
            win_ids = [
                ("opacity", tr(L, "tip_opacity")),
                ("compact", tr(L, "tip_expand")),
                ("pin", pin_tip),
                ("settings", tr(L, "tip_settings")),
                ("close", close_tip),
            ]
            wx_start = cr.right() - 14.0 - (len(win_ids) * btn_s + (len(win_ids) - 1) * gap)
            wy = cr.top() + 10.0
            self._top_buttons = []
            wx = wx_start
            for bid, tip in win_ids:
                self._top_buttons.append(
                    ControlButton(
                        id=bid,
                        rect=QRectF(wx, wy, btn_s, btn_s),
                        tooltip=tip,
                        active=(bid == "pin" and self._on_top) or (bid == "compact" and self._compact),
                    )
                )
                wx += btn_s + gap

            pb_ids = [
                ("prev", tr(L, "tip_prev")),
                ("play", tr(L, "tip_play")),
                ("next", tr(L, "tip_next")),
            ]
            pb_s = 26.0
            pb_gap = 4.0
            px = cr.right() - 14.0 - (len(pb_ids) * pb_s + (len(pb_ids) - 1) * pb_gap)
            py = cr.top() + 44.0
            self._bottom_buttons = []
            for bid, tip in pb_ids:
                self._bottom_buttons.append(
                    ControlButton(id=bid, rect=QRectF(px, py, pb_s, pb_s), tooltip=tip)
                )
                px += pb_s + pb_gap
            return

        ids_top = [
            ("opacity", tr(L, "tip_opacity")),
            ("compact", tr(L, "tip_compact")),
            ("pin", pin_tip),
            ("settings", tr(L, "tip_settings")),
            ("min", tr(L, "tip_min")),
            ("close", close_tip),
        ]
        total_w = len(ids_top) * btn_s + (len(ids_top) - 1) * gap
        x = cr.right() - 12.0 - total_w
        y = cr.top() + 12.0
        self._top_buttons = []
        for bid, tip in ids_top:
            self._top_buttons.append(
                ControlButton(
                    id=bid,
                    rect=QRectF(x, y, btn_s, btn_s),
                    tooltip=tip,
                    active=(bid == "pin" and self._on_top) or (bid == "compact" and self._compact),
                )
            )
            x += btn_s + gap

        by = cr.bottom() - 16.0 - btn_s
        bx = cr.left() + 14.0
        self._bottom_buttons = [
            ControlButton("prev", QRectF(bx, by, btn_s, btn_s), tr(L, "tip_prev")),
            ControlButton("play", QRectF(bx + btn_s + 2, by, btn_s, btn_s), tr(L, "tip_play")),
            ControlButton("next", QRectF(bx + (btn_s + 2) * 2, by, btn_s, btn_s), tr(L, "tip_next")),
        ]

        # Right-aligned sync nudge pill (leaves room for bottom-right resize grip)
        rx = cr.right() - 22.0
        self._bottom_buttons.append(
            ControlButton("sync_plus", QRectF(rx - 30, by + 1, 30, btn_s - 2), tr(L, "tip_sync_plus"), "+0.5")
        )
        self._bottom_buttons.append(
            ControlButton("sync_reset", QRectF(rx - 66, by + 1, 34, btn_s - 2), tr(L, "tip_sync_reset"), "0.0s")
        )
        self._bottom_buttons.append(
            ControlButton("sync_minus", QRectF(rx - 98, by + 1, 30, btn_s - 2), tr(L, "tip_sync_minus"), "-0.5")
        )

    # ------------------------------------------------------------------
    # State updates & lyrics fetching
    # ------------------------------------------------------------------
    def _current_pos(self) -> float:
        pos = self._base_pos
        if self._is_playing:
            pos += time.monotonic() - self._base_mono
        if self._duration > 0.0:
            pos = min(pos, self._duration)
        return max(0.0, pos)

    def _on_smtc_state(self, state: dict[str, Any]) -> None:
        spotify_running = bool(state.get("spotify_running") or state.get("active"))

        # Handle Auto Show/Hide based on Spotify process + SMTC presence
        if self._follow_spotify:
            if spotify_running:
                self._spotify_gone_since = None
                if not self.isVisible() and not self._user_hidden:
                    self.show()
                    self.raise_()
                    self._act_show.setText(tr(self._lang, "menu_hide"))
            else:
                now = time.monotonic()
                if self._spotify_gone_since is None:
                    self._spotify_gone_since = now
                elif (now - self._spotify_gone_since) >= 3.0:
                    if self.isVisible():
                        self.hide()
                        self._act_show.setText(tr(self._lang, "menu_show"))
                    # Always reset manual hide when Spotify closes so reopening pops it right back up
                    self._user_hidden = False

        if not state.get("active"):
            changed = self._active or self._track_key is not None
            self._active = False
            self._is_playing = False
            if changed:
                self._track_key = None
                self._lyrics = None
                self._lyrics_loading = False
                self._line_idx = -1
                self._title = tr(self._lang, "waiting_title")
                self._artist = tr(self._lang, "waiting_artist")
                self._duration = 0.0
                self._base_pos = 0.0
                self._art_image = None
                self._art_pixmap = None
                self._accent = QColor(DEFAULT_ACCENT)
                self._tray.setIcon(_make_tray_icon(self._accent))
                self.update()
            self._stop_tick()
            return

        self._active = True
        self._is_playing = bool(state.get("is_playing"))
        self._base_pos = float(state.get("position") or 0.0)
        self._base_mono = time.monotonic()
        self._duration = float(state.get("duration") or 0.0)

        tkey = state.get("track_key")
        if tkey != self._track_key:
            self._track_key = tkey
            self._player = state.get("player") or "Music"
            self._title = state.get("title") or tr(self._lang, "unknown_track")
            self._artist = state.get("artist") or tr(self._lang, "unknown_artist")
            album = state.get("album") or ""
            self._sync_offset = 0.0
            self._line_idx = -1
            self._plain_scroll_y = 0.0
            self._scroll_y = 0.0
            self._scroll_to = 0.0
            self._scroll_animating = False
            self._lyrics = None
            self._lyrics_loading = True

            raw_thumb = state.get("thumbnail")
            if raw_thumb:
                img = QImage.fromData(raw_thumb)
                if not img.isNull():
                    self._art_image = img
                    self._art_pixmap = None  # rebuild lazily at exact DPR
                    self._accent = _extract_harmonized_accent(img)
                else:
                    self._art_image = None
                    self._art_pixmap = None
                    self._accent = QColor(DEFAULT_ACCENT)
            else:
                self._art_image = None
                self._art_pixmap = None
                self._accent = QColor(DEFAULT_ACCENT)

            self._tray.setIcon(_make_tray_icon(self._accent))
            self._tray.setToolTip(f"{self._title} — {self._artist} · {self._player}")

            # Fetch lyrics off the GUI thread
            title_c, artist_c, dur_c = self._title, self._artist, self._duration
            def _fetch() -> None:
                res = fetch_lyrics(title_c, artist_c, album, dur_c)
                self.lyrics_loaded.emit(tkey, res)
            self._executor.submit(_fetch)
            self.update()

        self._update_active_line()
        if self._is_playing and self.isVisible():
            self._ensure_tick()
        elif not self._scroll_animating:
            self._stop_tick()
            self.update()

    def _on_lyrics_loaded(self, track_key: str, data: dict[str, Any]) -> None:
        if track_key != self._track_key:
            return
        self._lyrics = data
        self._lyrics_loading = False
        self._line_idx = -1
        self._plain_scroll_y = 0.0
        self._update_active_line(immediate=True)
        self.update()

    def _synced_lines(self) -> list[dict[str, Any]]:
        if self._lyrics and self._lyrics.get("synced"):
            return self._lyrics.get("lines") or []
        return []

    def _compact_lyric_texts(self, idx: int) -> tuple[str, str]:
        """Return (primary, secondary) display lines for compact mode."""
        lines = self._synced_lines()
        if lines and 0 <= idx < len(lines):
            cur = lines[idx].get("text") or ""
            nxt = ""
            for j in range(idx + 1, len(lines)):
                cand = (lines[j].get("text") or "").strip()
                if cand:
                    nxt = cand
                    break
            if not nxt and self._active:
                nxt = f"{self._title}  ·  {self._artist}"
            return cur, nxt
        return "", ""

    def _update_active_line(self, immediate: bool = False) -> None:
        lines = self._synced_lines()
        if not lines:
            return
        target = self._current_pos() + self._sync_offset
        idx = 0
        for i, item in enumerate(lines):
            if item["time"] <= target:
                idx = i
            else:
                break
        if idx == self._line_idx and not immediate:
            return
        old_idx = self._line_idx
        if self._compact and not immediate and 0 <= old_idx < len(lines) and self.isVisible():
            self._compact_prev_line, self._compact_prev_next = self._compact_lyric_texts(old_idx)
            self._compact_trans_start = time.monotonic()
            self._compact_trans_animating = True
        else:
            self._compact_trans_animating = False
        self._line_idx = idx
        self._compact_line_change_mono = time.monotonic()
        self._recompute_scroll_target(immediate=immediate)

    def _lyrics_stage_rect(self) -> QRectF:
        cr = self._card_rect()
        return QRectF(cr.left() + 18.0, cr.top() + 62.0, cr.width() - 36.0, max(40.0, cr.height() - 62.0 - 40.0))

    def _measure_lines(self, width: float) -> list[tuple[float, float, int]]:
        """Return list of (y_top, height, line_index) for synced lyrics."""
        lines = self._synced_lines()
        if not lines or width <= 40:
            return []
        layout: list[tuple[float, float, int]] = []
        y = 0.0
        gap = 13.5
        for i, item in enumerate(lines):
            text = item.get("text") or ""
            is_act = i == self._line_idx
            is_near = abs(i - self._line_idx) <= 1
            font = self._font_lyric_active if is_act else (self._font_lyric_near if is_near else self._font_lyric_far)
            if not text:
                h = 22.0
            else:
                fm = QFontMetricsF(font)
                br = fm.boundingRect(QRectF(0, 0, width, 400), Qt.TextFlag.TextWordWrap, text)
                h = max(fm.height(), br.height())
            layout.append((y, h, i))
            y += h + gap
        return layout

    def _recompute_scroll_target(self, immediate: bool = False) -> None:
        if self._compact:
            if self._compact_trans_animating:
                self._ensure_tick()
            self.update()
            return
        if not immediate and time.monotonic() < self._manual_scroll_until:
            self.update()
            return
        stage = self._lyrics_stage_rect()
        layout = self._measure_lines(stage.width())
        if not layout or self._line_idx < 0 or self._line_idx >= len(layout):
            return
        y_top, h, _ = layout[self._line_idx]
        # Place active line slightly above vertical center (optical balance)
        target = (y_top + h * 0.5) - (stage.height() * 0.44)
        if immediate or not self.isVisible():
            self._scroll_y = target
            self._scroll_to = target
            self._scroll_animating = False
            self.update()
        else:
            self._scroll_from = self._scroll_y
            self._scroll_to = target
            self._scroll_anim_start = time.monotonic()
            self._scroll_animating = True
            self._ensure_tick()

    # ------------------------------------------------------------------
    # Adaptive Timer (60fps only while animating, 120ms steady, 0ms idle)
    # ------------------------------------------------------------------
    def _is_animating(self) -> bool:
        return self._scroll_animating or self._compact_trans_animating or self._compact_marquee_active

    def _ensure_tick(self) -> None:
        desired = 16 if self._is_animating() else 120
        if not self._tick_timer.isActive() or self._tick_timer.interval() != desired:
            self._tick_timer.start(desired)

    def _stop_tick(self) -> None:
        if self._tick_timer.isActive():
            self._tick_timer.stop()

    def _on_tick(self) -> None:
        needs_repaint = False

        if self._scroll_animating:
            elapsed = time.monotonic() - self._scroll_anim_start
            t = min(1.0, elapsed / self._scroll_anim_dur)
            self._scroll_y = self._scroll_from + (self._scroll_to - self._scroll_from) * _expo_out(t)
            needs_repaint = True
            if t >= 1.0:
                self._scroll_animating = False
                self._scroll_y = self._scroll_to
                self._ensure_tick()

        if self._compact_trans_animating:
            elapsed = time.monotonic() - self._compact_trans_start
            needs_repaint = True
            if elapsed >= self._compact_trans_dur:
                self._compact_trans_animating = False
                self._ensure_tick()

        if self._compact and self._active and self._is_playing and self._compact_marquee_active:
            needs_repaint = True

        if self._active and self._is_playing:
            old_idx = self._line_idx
            self._update_active_line()
            # Resume auto-centering once manual scroll pause expires
            if (
                not self._compact
                and self._manual_scroll_until > 0.0
                and time.monotonic() >= self._manual_scroll_until
            ):
                self._manual_scroll_until = 0.0
                self._recompute_scroll_target(immediate=False)
            # Repaint on line change, progress bar movement, or interlude dots
            if self._line_idx != old_idx:
                needs_repaint = True
            elif self._duration > 0:
                needs_repaint = True
        elif not self._is_animating():
            self._stop_tick()

        # Keep timer rate synced with marquee state
        if self._tick_timer.isActive():
            self._ensure_tick()

        if needs_repaint:
            self.update()

    def _animate_hover(self, target: float) -> None:
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_alpha)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def _on_hover_anim(self, val: float) -> None:
        self._hover_alpha = float(val)
        self.update()

    # ------------------------------------------------------------------
    # Painting (True Per-Pixel Alpha Rounded Glass)
    # ------------------------------------------------------------------
    def _get_art_pixmap(self, size_px: int, radius_px: float) -> Optional[QPixmap]:
        if self._art_image is None or self._art_image.isNull():
            return None
        dpr = self.devicePixelRatioF()
        if self._art_pixmap is None or self._art_pixmap_size != size_px:
            self._art_pixmap = _rounded_pixmap(self._art_image, size_px, dpr, radius_px)
            self._art_pixmap_size = size_px
        return self._art_pixmap

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        cr = self._card_rect()
        rad = self._card_radius()

        # 1. Seamless cached 9-slice soft Gaussian drop shadow (zero steps, zero clipping)
        dpr = self.devicePixelRatioF()
        sh_key = (self.width(), self.height(), round(rad, 1), round(dpr, 2))
        if self._shadow_cache is None or self._shadow_cache_key != sh_key:
            self._shadow_cache = build_soft_shadow_pixmap(
                self.width(),
                self.height(),
                cr,
                rad,
                dpr,
                blur=22.0,
                dy=2.5,
                max_alpha=54,
            )
            self._shadow_cache_key = sh_key
        p.drawPixmap(0, 0, self._shadow_cache)

        # 2. Clipped card body (smoked obsidian material)
        card_path = QPainterPath()
        card_path.addRoundedRect(cr, rad, rad)
        p.save()
        p.setClipPath(card_path)

        base_alpha = int(round(self._opacity * 255))
        top_delta = int(round(8 * self._opacity))
        bg_grad = QLinearGradient(cr.topLeft(), cr.bottomLeft())
        bg_grad.setColorAt(0.0, QColor(20, 21, 26, min(255, base_alpha + top_delta)))
        bg_grad.setColorAt(1.0, QColor(11, 12, 15, base_alpha))
        p.fillRect(cr, bg_grad)

        # Restrained dithered material tone wash from album art (top-left only, zero banding)
        wash_alpha = int(round((34 if self._active else 20) * max(0.35, self._opacity)))
        w_key = (self._accent.red(), self._accent.green(), self._accent.blue(), wash_alpha)
        if self._wash_cache is None or self._wash_cache_key != w_key:
            self._wash_cache = build_dithered_wash_image(self._accent, wash_alpha, size=256)
            self._wash_cache_key = w_key
        wash_side = max(cr.width() * 0.72, 220.0)
        p.drawImage(QRectF(cr.left() - wash_side * 0.08, cr.top() - wash_side * 0.08, wash_side, wash_side), self._wash_cache)

        if self._compact:
            self._paint_compact(p, cr)
        else:
            self._paint_expanded(p, cr)

        # Hairline bottom progress bar
        self._paint_progress(p, cr)

        # Custom sleek glass hover tooltip pill (drawn above card content)
        self._paint_tooltip(p, cr)

        p.restore()

        # 3. Hairline specular inner border rim (12–16% top, 6% bottom)
        rim_grad = QLinearGradient(cr.topLeft(), cr.bottomLeft())
        rim_grad.setColorAt(0.0, QColor(255, 255, 255, 44))
        rim_grad.setColorAt(0.35, QColor(255, 255, 255, 22))
        rim_grad.setColorAt(1.0, QColor(255, 255, 255, 14))
        p.setPen(QPen(rim_grad, 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(cr.adjusted(0.5, 0.5, -0.5, -0.5), rad - 0.5, rad - 0.5)

        p.end()

    def _paint_art(self, p: QPainter, x: float, y: float, size: int, radius: float) -> None:
        pm = self._get_art_pixmap(size, radius)
        if pm is not None:
            p.drawPixmap(QRectF(x, y, size, size), pm, QRectF(pm.rect()))
        else:
            # Calm minimalist placeholder tile
            tile = QRectF(x, y, size, size)
            p.setBrush(QColor(255, 255, 255, 16))
            p.setPen(QPen(QColor(255, 255, 255, 28), 1.0))
            p.drawRoundedRect(tile, radius, radius)
            # Minimal note mark (2 strokes + oval)
            cx, cy = tile.center().x(), tile.center().y()
            c = QColor(self._accent)
            c.setAlpha(200)
            p.setPen(QPen(c, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(c)
            p.drawEllipse(QPointF(cx - 3.0, cy + 4.5), 3.0, 2.3)
            p.drawLine(QPointF(cx - 0.2, cy + 4.2), QPointF(cx - 0.2, cy - 5.5))
            p.drawLine(QPointF(cx - 0.2, cy - 5.5), QPointF(cx + 5.2, cy - 3.5))

    def _paint_compact_line(
        self,
        p: QPainter,
        rect: QRectF,
        text: str,
        font: QFont,
        color: QColor,
        is_interlude: bool = False,
        allow_marquee: bool = False,
    ) -> None:
        if is_interlude:
            if allow_marquee:
                self._compact_marquee_active = False
            self._draw_interlude_dots(p, rect.center().y(), active=color.alpha() > 160, x_offset=rect.left() + 2.0)
            return
        if not text:
            if allow_marquee:
                self._compact_marquee_active = False
            return

        fm = QFontMetricsF(font)
        text_w = fm.horizontalAdvance(text)
        avail_w = rect.width()
        if avail_w <= 12.0:
            return

        # Fast direct path when text fits comfortably
        if text_w <= avail_w - 1.0:
            if allow_marquee:
                self._compact_marquee_active = False
            p.setFont(font)
            p.setPen(color)
            p.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
            return

        # Compute optional smooth horizontal scroll offset (only for overflowing active line)
        offset_x = 0.0
        fade_left = False
        fade_right = True
        if allow_marquee and self._is_playing:
            overflow = text_w - avail_w + 14.0
            hold = 1.25
            speed = 32.0  # px/s
            scroll_dur = overflow / speed
            cycle = hold + scroll_dur + hold
            elapsed = max(0.0, time.monotonic() - self._compact_line_change_mono)
            pos_in_cycle = elapsed % cycle
            if pos_in_cycle <= hold:
                offset_x = 0.0
                self._compact_marquee_active = False
            elif pos_in_cycle >= hold + scroll_dur:
                offset_x = overflow
                self._compact_marquee_active = False
                fade_left = True
                fade_right = False
            else:
                offset_x = ((pos_in_cycle - hold) / scroll_dur) * overflow
                self._compact_marquee_active = True
                fade_left = offset_x > 2.0
                fade_right = offset_x < overflow - 2.0
        elif allow_marquee:
            self._compact_marquee_active = False

        # Render onto offscreen line buffer with TRUE soft edge feathering (zero hard cut letters)
        dpr = self.devicePixelRatioF()
        bw = max(1, int(round(avail_w * dpr)))
        bh = max(1, int(round(rect.height() * dpr)))
        if self._compact_line_buf is None or self._compact_line_buf_size != (bw, bh):
            self._compact_line_buf = QPixmap(bw, bh)
            self._compact_line_buf.setDevicePixelRatio(dpr)
            self._compact_line_buf_size = (bw, bh)

        buf = self._compact_line_buf
        buf.fill(Qt.GlobalColor.transparent)
        bp = QPainter(buf)
        bp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        bp.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        bp.setFont(font)
        bp.setPen(color)
        bp.drawText(
            QRectF(-offset_x, 0.0, text_w + 24.0, rect.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            text,
        )

        # Feather left/right edges smoothly with DestinationIn
        bp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        mask = QLinearGradient(0.0, 0.0, avail_w, 0.0)
        feather = min(28.0, avail_w * 0.22) / avail_w
        if fade_left:
            mask.setColorAt(0.0, QColor(0, 0, 0, 0))
            mask.setColorAt(feather, QColor(0, 0, 0, 255))
        else:
            mask.setColorAt(0.0, QColor(0, 0, 0, 255))
        if fade_right:
            mask.setColorAt(1.0 - feather, QColor(0, 0, 0, 255))
            mask.setColorAt(1.0, QColor(0, 0, 0, 0))
        else:
            mask.setColorAt(1.0, QColor(0, 0, 0, 255))
        bp.fillRect(QRectF(0.0, 0.0, avail_w, rect.height()), mask)
        bp.end()

        p.drawPixmap(rect, buf, QRectF(buf.rect()))

    def _paint_compact(self, p: QPainter, cr: QRectF) -> None:
        art_size = 56
        ax = cr.left() + 15.0
        ay = cr.top() + 16.0
        self._paint_art(p, ax, ay, art_size, 10.0)

        text_left = ax + art_size + 15.0
        # Always reserve space for the persistent Prev/Play/Next cluster
        pb_reserve = 108.0
        top_reserve = 152.0 * self._hover_alpha
        meta_w = max(80.0, (cr.right() - 14.0 - max(18.0, top_reserve)) - text_left)
        lyric_w = max(80.0, (cr.right() - 14.0 - pb_reserve) - text_left)

        # Rows 2 & 3: Active Lyric + Upcoming Lyric Preview
        lines = self._synced_lines()
        is_interlude = False
        has_synced = bool(lines and 0 <= self._line_idx < len(lines))
        has_plain = bool(self._lyrics and self._lyrics.get("plain"))

        # When no lyrics exist for an active track, show a calm vertically centered
        # Song Name + Artist layout (no duplicate header, no "No lyrics found").
        if self._active and not has_synced and not has_plain and not self._lyrics_loading:
            self._compact_marquee_active = False
            self._paint_compact_line(
                p, QRectF(text_left, cr.top() + 24.0, lyric_w, 24.0),
                self._title, self._font_lyric_compact, QColor(250, 248, 244, 248),
            )
            self._paint_compact_line(
                p, QRectF(text_left, cr.top() + 49.0, lyric_w, 19.0),
                self._artist, self._font_compact_next, QColor(255, 255, 255, 138),
            )
            div_x = cr.right() - 109.0
            p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
            p.drawLine(QPointF(div_x, cr.top() + 44.0), QPointF(div_x, cr.top() + 70.0))
            self._paint_buttons(p, self._bottom_buttons, 0.92 + 0.08 * self._hover_alpha)
            if self._hover_alpha > 0.01:
                self._paint_buttons(p, self._top_buttons, self._hover_alpha)
            return

        # Row 1: Song Name · Artist (always visible!)
        y_meta = cr.top() + 12.0
        h_meta = 18.0
        if self._active:
            fm_t = QFontMetricsF(self._font_meta_sm)
            t_str = self._title
            a_str = f"  ·  {self._artist}" if self._artist else ""
            p.setFont(self._font_meta_sm)
            t_elided = fm_t.elidedText(t_str, Qt.TextElideMode.ElideRight, int(meta_w))
            t_w = fm_t.horizontalAdvance(t_elided)
            p.setPen(QColor(246, 244, 240, 224))
            p.drawText(QRectF(text_left, y_meta, min(t_w + 2.0, meta_w), h_meta), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t_elided)
            rem_w = meta_w - t_w
            if a_str and rem_w > 24.0:
                p.setPen(QColor(255, 255, 255, 118))
                a_elided = fm_t.elidedText(a_str, Qt.TextElideMode.ElideRight, int(rem_w))
                p.drawText(QRectF(text_left + t_w, y_meta, rem_w, h_meta), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, a_elided)
        else:
            self._paint_compact_line(
                p,
                QRectF(text_left, y_meta, meta_w, h_meta),
                self._title,
                self._font_meta_sm,
                QColor(246, 244, 240, 200),
            )

        if has_synced:
            main_text, sub_text = self._compact_lyric_texts(self._line_idx)
            is_interlude = not main_text.strip()
        elif self._lyrics_loading:
            main_text = tr(self._lang, "finding_lyrics")
            sub_text = ""
        elif has_plain:
            plain = [ln for ln in (self._lyrics.get("plain") or []) if ln.strip()]
            idx = max(0, min(len(plain) - 1, int(self._plain_scroll_y // 24))) if plain else 0
            main_text = plain[idx] if plain else self._title
            sub_text = plain[idx + 1] if idx + 1 < len(plain) else ""
        else:
            main_text = tr(self._lang, "play_prompt")
            sub_text = tr(self._lang, "waiting_artist")

        y1 = cr.top() + 33.0
        h1 = 24.0
        y2 = cr.top() + 59.0
        h2 = 18.0

        p.save()
        p.setClipRect(QRectF(text_left - 2.0, cr.top() + 28.0, lyric_w + 4.0, cr.height() - 38.0))

        if self._compact_trans_animating and has_synced:
            raw_t = min(1.0, (time.monotonic() - self._compact_trans_start) / self._compact_trans_dur)
            e = _expo_out(raw_t)
            slide_px = 9.0

            out_a = 1.0 - e
            if out_a > 0.02:
                prev_main_c = QColor(248, 246, 242, int(248 * out_a))
                prev_sub_c = QColor(255, 255, 255, int(120 * out_a))
                self._paint_compact_line(
                    p, QRectF(text_left, y1 - slide_px * e, lyric_w, h1),
                    self._compact_prev_line, self._font_lyric_compact, prev_main_c,
                    is_interlude=not self._compact_prev_line.strip(),
                )
                self._paint_compact_line(
                    p, QRectF(text_left, y2 - slide_px * 0.65 * e, lyric_w, h2),
                    self._compact_prev_next, self._font_compact_next, prev_sub_c,
                )

            in_main_c = QColor(250, 248, 244, int(252 * e))
            in_sub_c = QColor(255, 255, 255, int(124 * e))
            self._paint_compact_line(
                p, QRectF(text_left, y1 + slide_px * (1.0 - e), lyric_w, h1),
                main_text, self._font_lyric_compact, in_main_c, is_interlude=is_interlude,
            )
            self._paint_compact_line(
                p, QRectF(text_left, y2 + slide_px * 0.65 * (1.0 - e), lyric_w, h2),
                sub_text, self._font_compact_next, in_sub_c,
            )
        else:
            main_c = QColor(250, 248, 244, 252 if has_synced else 190)
            sub_c = QColor(255, 255, 255, 124)
            self._paint_compact_line(
                p, QRectF(text_left, y1, lyric_w, h1),
                main_text, self._font_lyric_compact, main_c,
                is_interlude=is_interlude, allow_marquee=has_synced,
            )
            self._paint_compact_line(
                p, QRectF(text_left, y2, lyric_w, h2),
                sub_text, self._font_compact_next, sub_c,
            )

        p.restore()

        # Subtle vertical divider separating lyrics from playback controls
        div_x = cr.right() - 109.0
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.drawLine(QPointF(div_x, cr.top() + 44.0), QPointF(div_x, cr.top() + 70.0))

        # Always-visible playback controls (Prev / Play-Pause / Next)
        self._paint_buttons(p, self._bottom_buttons, 0.92 + 0.08 * self._hover_alpha)

        # Hover-revealed window controls (Opacity / Expand / Pin / Close)
        if self._hover_alpha > 0.01:
            self._paint_buttons(p, self._top_buttons, self._hover_alpha)

    def _paint_expanded(self, p: QPainter, cr: QRectF) -> None:
        # Header: Album art + full-width Title/Artist (controls crossfade on hover!)
        art_size = 36
        ax = cr.left() + 16.0
        ay = cr.top() + 13.0
        self._paint_art(p, ax, ay, art_size, 8.0)

        text_left = ax + art_size + 12.0
        # Full width when not hovering; reserves compact space ONLY when hovered
        reserve = 176.0 * self._hover_alpha
        text_w = max(90.0, (cr.right() - 16.0 - reserve) - text_left)

        fm_t = QFontMetricsF(self._font_title)
        p.setFont(self._font_title)
        p.setPen(QColor(246, 244, 240, 245))
        p.drawText(
            QRectF(text_left, ay + 1.0, text_w, 19.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            fm_t.elidedText(self._title, Qt.TextElideMode.ElideRight, int(text_w)),
        )

        fm_a = QFontMetricsF(self._font_artist)
        p.setFont(self._font_artist)
        p.setPen(QColor(255, 255, 255, 136))
        p.drawText(
            QRectF(text_left, ay + 19.0, text_w, 16.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            fm_a.elidedText(self._artist, Qt.TextElideMode.ElideRight, int(text_w)),
        )

        # Quiet hairline separator under header
        p.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
        p.drawLine(QPointF(cr.left() + 16.0, cr.top() + 58.0), QPointF(cr.right() - 16.0, cr.top() + 58.0))

        # Lyrics stage with TRUE transparent top/bottom alpha mask
        stage = self._lyrics_stage_rect()
        self._paint_lyrics_feathered(p, stage)

        # Hover controls (top-right pill + bottom playback/sync strip)
        if self._hover_alpha > 0.01:
            # Subtle bottom scrim so hover controls read crisply over lyrics
            scrim = QLinearGradient(cr.left(), cr.bottom() - 56, cr.left(), cr.bottom())
            scrim.setColorAt(0.0, QColor(12, 13, 16, 0))
            scrim.setColorAt(1.0, QColor(12, 13, 16, int(195 * self._hover_alpha)))
            p.fillRect(QRectF(cr.left(), cr.bottom() - 56, cr.width(), 56), scrim)

            self._paint_buttons(p, self._top_buttons, self._hover_alpha)
            self._paint_buttons(p, self._bottom_buttons, self._hover_alpha)

            # Subtle resize grip tucked inside bottom-right safe corner
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, int(76 * self._hover_alpha)))
            gx, gy = cr.right() - 10.5, cr.bottom() - 10.5
            for dx, dy in ((0.0, 0.0), (-4.0, 0.0), (0.0, -4.0)):
                p.drawEllipse(QPointF(gx + dx, gy + dy), 1.0, 1.0)

    def _paint_lyrics_feathered(self, p: QPainter, stage: QRectF) -> None:
        dpr = self.devicePixelRatioF()
        bw = max(1, int(round(stage.width() * dpr)))
        bh = max(1, int(round(stage.height() * dpr)))
        if self._lyrics_buf is None or self._lyrics_buf_size != (bw, bh):
            self._lyrics_buf = QPixmap(bw, bh)
            self._lyrics_buf.setDevicePixelRatio(dpr)
            self._lyrics_buf_size = (bw, bh)

        buf = self._lyrics_buf
        buf.fill(Qt.GlobalColor.transparent)
        bp = QPainter(buf)
        bp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        bp.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        w, h = stage.width(), stage.height()
        lines = self._synced_lines()

        if not self._active:
            self._draw_centered_message(bp, w, h, tr(self._lang, "play_prompt"))
        elif self._lyrics_loading:
            self._draw_centered_message(bp, w, h, tr(self._lang, "finding_lyrics"))
        elif lines:
            layout = self._measure_lines(w)
            for y_top, lh, idx in layout:
                draw_y = y_top - self._scroll_y
                if draw_y + lh < -20 or draw_y > h + 20:
                    continue
                text = lines[idx].get("text") or ""
                dist = abs(idx - self._line_idx)
                is_act = dist == 0
                is_hov_line = idx == self._hover_lyric_idx

                if is_hov_line:
                    bp.setPen(Qt.PenStyle.NoPen)
                    bp.setBrush(QColor(255, 255, 255, 16))
                    bp.drawRoundedRect(QRectF(0.0, draw_y - 3.0, w, lh + 8.0), 8.0, 8.0)

                if not text:
                    # Minimalist interlude indicator
                    self._draw_interlude_dots(bp, draw_y + lh * 0.5, is_act, x_offset=8.0 if is_hov_line else 4.0)
                    continue

                if is_act:
                    bp.setFont(self._font_lyric_active)
                    bp.setPen(QColor(250, 248, 244, 252))
                elif is_hov_line:
                    bp.setFont(self._font_lyric_near)
                    bp.setPen(QColor(246, 244, 240, 224))
                elif dist == 1:
                    bp.setFont(self._font_lyric_near)
                    bp.setPen(QColor(255, 255, 255, 134))
                elif dist == 2:
                    bp.setFont(self._font_lyric_far)
                    bp.setPen(QColor(255, 255, 255, 78))
                else:
                    bp.setFont(self._font_lyric_far)
                    bp.setPen(QColor(255, 255, 255, 44))

                tx = 8.0 if is_hov_line else 0.0
                text_w = w - 52.0 if is_hov_line else w
                bp.drawText(
                    QRectF(tx, draw_y, text_w, lh + 4),
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
                    text,
                )

                if is_hov_line:
                    t_lbl = _format_time(lines[idx]["time"])
                    tc = QColor(self._accent)
                    tc.setAlpha(205)
                    bp.setFont(self._font_meta_sm)
                    bp.setPen(tc)
                    bp.drawText(
                        QRectF(w - 46.0, draw_y, 38.0, lh + 4),
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                        t_lbl,
                    )
        elif self._lyrics and self._lyrics.get("plain"):
            y = 14.0 - self._plain_scroll_y
            bp.setFont(self._font_lyric_near)
            fm = QFontMetricsF(self._font_lyric_near)
            for text in self._lyrics["plain"]:
                if not text:
                    y += 14.0
                    continue
                br = fm.boundingRect(QRectF(0, 0, w, 200), Qt.TextFlag.TextWordWrap, text)
                lh = max(fm.height(), br.height())
                if y + lh > -10 and y < h + 10:
                    bp.setPen(QColor(240, 238, 234, 195))
                    bp.drawText(
                        QRectF(0, y, w, lh + 4),
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
                        text,
                    )
                y += lh + 10.0
        else:
            # Show song name and artist calmly instead of "No lyrics found"
            cy = h * 0.5
            bp.setFont(self._font_lyric_active)
            bp.setPen(QColor(248, 246, 242, 232))
            bp.drawText(
                QRectF(0, cy - 28.0, w, 28.0),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine,
                QFontMetricsF(self._font_lyric_active).elidedText(self._title, Qt.TextElideMode.ElideRight, int(w)),
            )
            bp.setFont(self._font_artist)
            bp.setPen(QColor(255, 255, 255, 134))
            bp.drawText(
                QRectF(0, cy + 4.0, w, 20.0),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine,
                QFontMetricsF(self._font_artist).elidedText(self._artist, Qt.TextElideMode.ElideRight, int(w)),
            )

        # Apply true vertical alpha feathering mask at top & bottom edges
        bp.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        mask = QLinearGradient(0, 0, 0, h)
        mask.setColorAt(0.0, QColor(0, 0, 0, 0))
        mask.setColorAt(0.16, QColor(0, 0, 0, 255))
        mask.setColorAt(0.80, QColor(0, 0, 0, 255))
        mask.setColorAt(1.0, QColor(0, 0, 0, 0))
        bp.fillRect(QRectF(0, 0, w, h), mask)
        bp.end()

        p.drawPixmap(stage, buf, QRectF(buf.rect()))

    def _draw_centered_message(self, p: QPainter, w: float, h: float, msg: str) -> None:
        p.setFont(self._font_status)
        p.setPen(QColor(255, 255, 255, 118))
        p.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, msg)

    def _draw_interlude_dots(self, p: QPainter, cy: float, active: bool, x_offset: float = 4.0) -> None:
        phase = (time.monotonic() * 2.4) if (active and self._is_playing) else 0.0
        for i in range(3):
            if active:
                pulse = 0.45 + 0.55 * (0.5 + 0.5 * (1.0 - abs(((phase - i * 0.45) % 2.0) - 1.0)))
                c = QColor(self._accent)
                c.setAlpha(int(215 * pulse))
            else:
                c = QColor(255, 255, 255, 58)
            p.setBrush(c)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(x_offset + i * 11.0, cy), 2.5, 2.5)

    def _paint_buttons(self, p: QPainter, buttons: list[ControlButton], alpha_mul: float) -> None:
        for b in buttons:
            is_hov = b.id == self._hover_btn_id
            is_prs = b.id == self._pressed_btn_id

            # Quiet fill on hover (no shadow, no lift — per taste-skill)
            if is_hov:
                bg = QColor(220, 75, 75, int(68 * alpha_mul)) if b.id == "close" else QColor(255, 255, 255, int(28 * alpha_mul))
                p.setBrush(bg)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(b.rect, 7.0, 7.0)

            scale = 0.94 if is_prs else 1.0
            cx, cy = b.rect.center().x(), b.rect.center().y()
            p.save()
            p.translate(cx, cy)
            p.scale(scale, scale)

            # Icon / label color
            if b.id == "close" and is_hov:
                fg = QColor(255, 190, 190, int(245 * alpha_mul))
            elif b.active or (b.id == "sync_reset" and abs(self._sync_offset) >= 0.05):
                fg = QColor(self._accent)
                fg.setAlpha(int(240 * alpha_mul))
            elif is_hov:
                fg = QColor(255, 255, 255, int(245 * alpha_mul))
            else:
                fg = QColor(255, 255, 255, int(162 * alpha_mul))

            if b.id.startswith("sync_"):
                p.setFont(self._font_meta_sm)
                label = b.label
                if b.id == "sync_reset":
                    if abs(self._sync_offset) < 0.05:
                        label = "0.0s"
                    else:
                        label = f"{self._sync_offset:+.1f}s"
                p.setPen(fg)
                p.drawText(QRectF(-b.rect.width() / 2, -b.rect.height() / 2, b.rect.width(), b.rect.height()), Qt.AlignmentFlag.AlignCenter, label)
            else:
                self._draw_vector_icon(p, b.id, fg)

            p.restore()

    def _draw_vector_icon(self, p: QPainter, icon_id: str, color: QColor) -> None:
        """Crisp uniform 1.5px stroke geometric icons (round caps & joins)."""
        pen = QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        if icon_id == "close":
            p.drawLine(QPointF(-4, -4), QPointF(4, 4))
            p.drawLine(QPointF(4, -4), QPointF(-4, 4))
        elif icon_id == "min":
            p.drawLine(QPointF(-4.5, 2.5), QPointF(4.5, 2.5))
        elif icon_id == "pin":
            p.drawLine(QPointF(0, 5.2), QPointF(0, 1.8))
            p.drawLine(QPointF(-3.8, 1.8), QPointF(3.8, 1.8))
            p.drawLine(QPointF(-2.6, 1.8), QPointF(-1.8, -3.8))
            p.drawLine(QPointF(2.6, 1.8), QPointF(1.8, -3.8))
            p.drawLine(QPointF(-3.2, -3.8), QPointF(3.2, -3.8))
        elif icon_id == "compact":
            if self._compact:
                p.drawRoundedRect(QRectF(-5, -4.5, 10, 9), 2, 2)
                p.drawLine(QPointF(-2.5, 0), QPointF(2.5, 0))
            else:
                p.drawRoundedRect(QRectF(-5, -2.5, 10, 5), 2, 2)
        elif icon_id == "settings":
            p.drawEllipse(QPointF(0, 0), 2.8, 2.8)
            for i in range(6):
                ang = i * (math.pi / 3.0)
                p.drawLine(
                    QPointF(math.cos(ang) * 3.1, math.sin(ang) * 3.1),
                    QPointF(math.cos(ang) * 5.0, math.sin(ang) * 5.0),
                )
        elif icon_id == "opacity":
            p.drawEllipse(QPointF(0, 0), 4.6, 4.6)
            path = QPainterPath()
            path.moveTo(0, -4.6)
            path.arcTo(QRectF(-4.6, -4.6, 9.2, 9.2), 90, -180)
            path.closeSubpath()
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(path)
        elif icon_id == "play":
            if self._is_playing:
                p.drawLine(QPointF(-2.4, -4.2), QPointF(-2.4, 4.2))
                p.drawLine(QPointF(2.4, -4.2), QPointF(2.4, 4.2))
            else:
                tri = QPainterPath()
                tri.moveTo(-2.5, -4.5)
                tri.lineTo(4.2, 0)
                tri.lineTo(-2.5, 4.5)
                tri.closeSubpath()
                p.setBrush(color)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawPath(tri)
        elif icon_id == "prev":
            p.drawLine(QPointF(-3.8, -4), QPointF(-3.8, 4))
            tri = QPainterPath()
            tri.moveTo(3.8, -4)
            tri.lineTo(-1.8, 0)
            tri.lineTo(3.8, 4)
            tri.closeSubpath()
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(tri)
        elif icon_id == "next":
            p.drawLine(QPointF(3.8, -4), QPointF(3.8, 4))
            tri = QPainterPath()
            tri.moveTo(-3.8, -4)
            tri.lineTo(1.8, 0)
            tri.lineTo(-3.8, 4)
            tri.closeSubpath()
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(tri)

    def _progress_bar_geometry(self, cr: QRectF) -> tuple[float, float, float]:
        left = cr.left() + 18.0
        right = cr.right() - 18.0
        y = cr.bottom() - 8.5
        return left, y, max(10.0, right - left)

    def _progress_hit_rect(self) -> QRectF:
        cr = self._card_rect()
        left, y, track_w = self._progress_bar_geometry(cr)
        return QRectF(left - 2.0, y - 6.0, track_w + 4.0, 14.0)

    def _pos_for_progress_x(self, x: float) -> float:
        cr = self._card_rect()
        left, _, track_w = self._progress_bar_geometry(cr)
        pct = max(0.0, min(1.0, (x - left) / track_w))
        return pct * self._duration

    def _seek_to(self, target_sec: float) -> None:
        if not self._active or self._duration <= 0.0:
            return
        pos = max(0.0, min(self._duration, float(target_sec)))
        self._base_pos = pos
        self._base_mono = time.monotonic()
        self._manual_scroll_until = 0.0
        self._update_active_line()
        self._worker.request_seek(pos)
        self.update()

    def _paint_progress(self, p: QPainter, cr: QRectF) -> None:
        left, y, track_w = self._progress_bar_geometry(cr)
        active_bar = self._hover_progress or self._seeking
        bar_h = 4.0 if active_bar else 2.0
        bar_y = y - (bar_h - 2.0) * 0.5

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 34 if active_bar else 20))
        p.drawRoundedRect(QRectF(left, bar_y, track_w, bar_h), bar_h * 0.5, bar_h * 0.5)

        if self._active and self._duration > 0.0:
            pct = max(0.0, min(1.0, self._current_pos() / self._duration))
            if self._seeking:
                pct = max(0.0, min(1.0, (self._hover_progress_x - left) / track_w))
            if pct > 0.002:
                fill_c = QColor(self._accent)
                fill_c.setAlpha(235 if active_bar else 215)
                p.setBrush(fill_c)
                p.drawRoundedRect(QRectF(left, bar_y, track_w * pct, bar_h), bar_h * 0.5, bar_h * 0.5)
            if active_bar:
                cx = left + track_w * pct
                p.setBrush(QColor(250, 248, 244, 250))
                p.drawEllipse(QPointF(cx, y + 1.0), 4.0, 4.0)

    def _schedule_tooltip(self, text: str, anchor: QPointF) -> None:
        if not text:
            self._hide_tooltip()
            return
        if text == self._tooltip_text and self._tooltip_visible:
            self._tooltip_anchor = anchor
            self.update()
            return
        self._tooltip_text = text
        self._tooltip_anchor = anchor
        self._tooltip_visible = False
        self._tooltip_timer.start(130)

    def _show_tooltip_now(self) -> None:
        if self._tooltip_text and (self._hover or self._seeking):
            self._tooltip_visible = True
            self.update()

    def _hide_tooltip(self) -> None:
        self._tooltip_timer.stop()
        if self._tooltip_visible or self._tooltip_text:
            self._tooltip_visible = False
            self._tooltip_text = ""
            self.update()

    def _paint_tooltip(self, p: QPainter, cr: QRectF) -> None:
        if not self._tooltip_visible or not self._tooltip_text:
            return
        fm = QFontMetricsF(self._font_tooltip)
        tw = fm.horizontalAdvance(self._tooltip_text)
        pw = tw + 14.0
        ph = 22.0
        ax, ay = self._tooltip_anchor.x(), self._tooltip_anchor.y()
        # Keep pill strictly inside the rounded card
        px = max(cr.left() + 8.0, min(cr.right() - pw - 8.0, ax - pw * 0.5))
        py = ay - ph - 8.0
        if py < cr.top() + 8.0:
            py = ay + 18.0
        if py + ph > cr.bottom() - 6.0:
            py = cr.bottom() - ph - 6.0

        pill = QRectF(px, py, pw, ph)
        p.setPen(QPen(QColor(255, 255, 255, 34), 1.0))
        p.setBrush(QColor(18, 19, 25, 240))
        p.drawRoundedRect(pill, 7.0, 7.0)

        p.setFont(self._font_tooltip)
        p.setPen(QColor(246, 244, 240, 242))
        p.drawText(pill, Qt.AlignmentFlag.AlignCenter, self._tooltip_text)

    def _hit_lyric_line(self, pos: QPointF) -> int:
        if self._compact or not self._active:
            return -1
        lines = self._synced_lines()
        if not lines:
            return -1
        stage = self._lyrics_stage_rect()
        if not stage.contains(pos):
            return -1
        layout = self._measure_lines(stage.width())
        local_y = pos.y() - stage.top()
        for y_top, lh, idx in layout:
            draw_y = y_top - self._scroll_y
            if draw_y - 4.0 <= local_y <= draw_y + lh + 6.0:
                return idx
        return -1

    # ------------------------------------------------------------------
    # Mouse, Wheel, & Drag/Resize Events
    # ------------------------------------------------------------------
    def _hit_button(self, pos: QPointF) -> Optional[ControlButton]:
        if self._compact:
            # Always-visible playback buttons
            for b in self._bottom_buttons:
                if b.rect.contains(pos):
                    return b
            if self._hover_alpha >= 0.25:
                for b in self._top_buttons:
                    if b.rect.contains(pos):
                        return b
            return None
        if self._hover_alpha < 0.25:
            return None
        for b in self._top_buttons + self._bottom_buttons:
            if b.rect.contains(pos):
                return b
        return None

    def _detect_resize_edges(self, pos: QPointF) -> tuple[bool, bool, bool, bool]:
        """Return (left, right, top, bottom) flags for generous edge/corner resizing."""
        cr = self._card_rect()
        outer_pad = 6.0
        inner_pad = 10.0
        corner_pad = 18.0

        # Ignore pointers far outside the card rim
        if not cr.adjusted(-outer_pad, -outer_pad, outer_pad, outer_pad).contains(pos):
            return (False, False, False, False)

        # Expanded corner hit zones (easier to grab)
        in_right = pos.x() >= cr.right() - inner_pad
        in_left = pos.x() <= cr.left() + inner_pad
        if self._compact:
            return (in_left, in_right, False, False)

        in_bottom = pos.y() >= cr.bottom() - inner_pad
        in_top = pos.y() <= cr.top() + inner_pad

        # Slightly enlarge bottom-right corner grip zone
        if pos.x() >= cr.right() - corner_pad and pos.y() >= cr.bottom() - corner_pad:
            return (False, True, False, True)

        return (in_left, in_right, in_top, in_bottom)

    @staticmethod
    def _cursor_for_edges(edges: tuple[bool, bool, bool, bool]) -> Qt.CursorShape:
        left, right, top, bottom = edges
        if (left and top) or (right and bottom):
            return Qt.CursorShape.SizeFDiagCursor
        if (right and top) or (left and bottom):
            return Qt.CursorShape.SizeBDiagCursor
        if left or right:
            return Qt.CursorShape.SizeHorCursor
        if top or bottom:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    def enterEvent(self, event) -> None:
        if not self._click_through:
            self._hover = True
            self._animate_hover(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if not self._resizing and not self._dragging and not self._seeking:
            self._hover = False
            self._hover_btn_id = None
            self._hover_progress = False
            self._hover_lyric_idx = -1
            self._hide_tooltip()
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self._animate_hover(0.0)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        pos = event.position()
        if event.button() == Qt.MouseButton.LeftButton:
            btn = self._hit_button(pos)
            if btn is not None:
                self._pressed_btn_id = btn.id
                self._hide_tooltip()
                self.update()
                return
            if self._active and self._duration > 0.0 and self._progress_hit_rect().contains(pos):
                self._seeking = True
                self._hover_progress_x = pos.x()
                target = self._pos_for_progress_x(pos.x())
                self._schedule_tooltip(_format_time(target), QPointF(pos.x(), self._progress_bar_geometry(self._card_rect())[1] - 4.0))
                self._show_tooltip_now()
                self.update()
                return
            edges = self._detect_resize_edges(pos)
            if any(edges):
                self._resizing = True
                self._resize_edges = edges
                self._resize_start_pos = event.globalPosition().toPoint()
                self._resize_start_geo = self.geometry()
                self.setCursor(self._cursor_for_edges(edges))
                self._hide_tooltip()
                return
            if self._card_rect().contains(pos):
                self._dragging = True
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                self._drag_start_pos = pos
                self._drag_moved = False
                self._hide_tooltip()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        if self._seeking:
            self._hover_progress_x = pos.x()
            target = self._pos_for_progress_x(pos.x())
            self._tooltip_text = _format_time(target)
            self._tooltip_anchor = QPointF(pos.x(), self._progress_bar_geometry(self._card_rect())[1] - 4.0)
            self._tooltip_visible = True
            self.update()
            return

        if self._resizing:
            delta = event.globalPosition().toPoint() - self._resize_start_pos
            geo = self._resize_start_geo
            left, right, top, bottom = self._resize_edges

            min_w = (360 if self._compact else 320) + SHADOW_PAD * 2
            max_w = 1100 + SHADOW_PAD * 2
            min_h = COMPACT_HEIGHT if self._compact else (180 + SHADOW_PAD * 2)
            max_h = COMPACT_HEIGHT if self._compact else (900 + SHADOW_PAD * 2)

            nx, ny = geo.x(), geo.y()
            nw, nh = geo.width(), geo.height()

            if right:
                nw = max(min_w, min(max_w, geo.width() + delta.x()))
            elif left:
                new_w = max(min_w, min(max_w, geo.width() - delta.x()))
                nx = geo.x() + (geo.width() - new_w)
                nw = new_w

            if not self._compact:
                if bottom:
                    nh = max(min_h, min(max_h, geo.height() + delta.y()))
                elif top:
                    new_h = max(min_h, min(max_h, geo.height() - delta.y()))
                    ny = geo.y() + (geo.height() - new_h)
                    nh = new_h

            if self._compact:
                self._compact_width = nw - SHADOW_PAD * 2
            else:
                self._expanded_size = (nw - SHADOW_PAD * 2, nh - SHADOW_PAD * 2)

            self.setGeometry(nx, ny, nw, nh)
            self._update_button_layout()
            self._recompute_scroll_target(immediate=True)
            return

        if self._dragging:
            if (pos - self._drag_start_pos).manhattanLength() > 4:
                self._drag_moved = True
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return

        btn = self._hit_button(pos)
        new_id = btn.id if btn else None
        if new_id != self._hover_btn_id:
            self._hover_btn_id = new_id
            self.update()

        if btn is not None:
            self._hover_progress = False
            self._hover_lyric_idx = -1
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self._schedule_tooltip(btn.tooltip, QPointF(btn.rect.center().x(), btn.rect.top()))
            return

        if self._active and self._duration > 0.0 and self._progress_hit_rect().contains(pos):
            self._hover_progress = True
            self._hover_progress_x = pos.x()
            self._hover_lyric_idx = -1
            target = self._pos_for_progress_x(pos.x())
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self._schedule_tooltip(
                _format_time(target),
                QPointF(pos.x(), self._progress_bar_geometry(self._card_rect())[1] - 4.0),
            )
            self._tooltip_visible = True
            self.update()
            return

        if self._hover_progress:
            self._hover_progress = False
            self.update()

        l_idx = self._hit_lyric_line(pos)
        if l_idx != self._hover_lyric_idx:
            self._hover_lyric_idx = l_idx
            self.update()
        if l_idx >= 0:
            lines = self._synced_lines()
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            if l_idx < len(lines):
                t_str = _format_time(lines[l_idx]["time"])
                self._schedule_tooltip(tr(self._lang, "tip_seek_line", time=t_str), QPointF(pos.x(), pos.y() - 4.0))
            return

        self._hide_tooltip()
        edges = self._detect_resize_edges(pos)
        self.setCursor(self._cursor_for_edges(edges))

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._seeking:
                self._seeking = False
                target = self._pos_for_progress_x(event.position().x())
                self._seek_to(target)
                self._hide_tooltip()
                return
            if self._pressed_btn_id is not None:
                pid = self._pressed_btn_id
                self._pressed_btn_id = None
                btn = self._hit_button(event.position())
                if btn is not None and btn.id == pid:
                    self._handle_button(pid)
                self.update()
                return
            if self._resizing:
                self._resizing = False
                self._resize_edges = (False, False, False, False)
                self.setCursor(self._cursor_for_edges(self._detect_resize_edges(event.position())))
                self._save_state()
                return
            if self._dragging:
                moved = getattr(self, "_drag_moved", True)
                self._dragging = False
                self.setCursor(Qt.CursorShape.ArrowCursor)
                if not moved:
                    l_idx = self._hit_lyric_line(event.position())
                    lines = self._synced_lines()
                    if 0 <= l_idx < len(lines):
                        self._seek_to(max(0.0, lines[l_idx]["time"] - self._sync_offset))
                        return
                self._save_state()
                return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if (
                self._hit_button(event.position()) is None
                and not self._progress_hit_rect().contains(event.position())
                and self._hit_lyric_line(event.position()) < 0
                and self._card_rect().contains(event.position())
            ):
                self._toggle_compact()
                return
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event) -> None:
        lines = self._synced_lines()
        if lines and not self._compact:
            stage = self._lyrics_stage_rect()
            layout = self._measure_lines(stage.width())
            if layout:
                total_h = layout[-1][0] + layout[-1][1]
                min_y = -stage.height() * 0.45
                max_y = max(min_y, total_h - stage.height() * 0.55)
                delta = -event.angleDelta().y() * 0.45
                self._scroll_y = max(min_y, min(max_y, self._scroll_y + delta))
                self._scroll_animating = False
                self._manual_scroll_until = time.monotonic() + 4.0
                self.update()
                return
        if self._lyrics and not self._lyrics.get("synced") and self._lyrics.get("plain"):
            delta = -event.angleDelta().y() * 0.45
            self._plain_scroll_y = max(0.0, self._plain_scroll_y + delta)
            self.update()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key.Key_Space:
            self._worker.request_action("play_pause")
        elif key == Qt.Key.Key_Left:
            self._sync_offset -= 0.5
            self._update_active_line()
        elif key == Qt.Key.Key_Right:
            self._sync_offset += 0.5
            self._update_active_line()
        elif key == Qt.Key.Key_R:
            self._sync_offset = 0.0
            self._update_active_line()
        elif key == Qt.Key.Key_M:
            self._toggle_compact()
        elif key == Qt.Key.Key_O:
            self._cycle_opacity()
        else:
            super().keyPressEvent(event)

    def _handle_button(self, bid: str) -> None:
        if bid == "close":
            # In follow-Spotify mode, X hides to tray so reopening Spotify still pops up.
            # Use the tray menu "Quit (Stop Watching)" to exit completely.
            if self._follow_spotify:
                if self.isVisible():
                    self._toggle_visible()
            else:
                self._quit_app()
        elif bid == "min":
            self._toggle_visible()
        elif bid == "pin":
            self._toggle_on_top()
        elif bid == "compact":
            self._toggle_compact()
        elif bid == "opacity":
            self._cycle_opacity()
        elif bid == "settings":
            self.open_settings()
        elif bid == "prev":
            self._worker.request_action("prev")
        elif bid == "play":
            self._worker.request_action("play_pause")
        elif bid == "next":
            self._worker.request_action("next")
        elif bid == "sync_minus":
            self._sync_offset -= 0.5
            self._update_active_line()
        elif bid == "sync_plus":
            self._sync_offset += 0.5
            self._update_active_line()
        elif bid == "sync_reset":
            self._sync_offset = 0.0
            self._update_active_line()


def _acquire_single_instance() -> Any:
    """Ensure only one lyrics widget runs at a time."""
    if sys.platform == "win32":
        ERROR_ALREADY_EXISTS = 183
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, "Local\\SpotifyPopupLyricsMutex")
        if not handle:
            return None
        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return None
        return handle
    try:
        import fcntl
        lock_file = open("/tmp/sotto.lock", "w")
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock_file
    except OSError:
        return None


def _release_single_instance(handle: Any) -> None:
    if sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(handle)
    else:
        try:
            handle.close()
        except Exception:
            pass


def main() -> None:
    mutex = _acquire_single_instance()
    if mutex is None:
        return

    follow_flag = "--follow-spotify" in sys.argv
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Sotto")

    widget = LyricsWidget(start_hidden_until_spotify=follow_flag)
    if not follow_flag:
        widget.show()
    exit_code = app.exec()
    _release_single_instance(mutex)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
