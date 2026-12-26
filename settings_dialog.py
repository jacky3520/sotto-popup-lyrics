"""Smoked-obsidian glass Settings & About dialog for Sotto."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, QUrl
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from i18n import LANG_LABELS, tr

SHADOW_PAD = 26
REPO_URL = "https://github.com/jacky3520/sotto-popup-lyrics"
RELEASES_URL = "https://github.com/jacky3520/sotto-popup-lyrics/releases"
ISSUES_URL = "https://github.com/jacky3520/sotto-popup-lyrics/issues"
LRCLIB_URL = "https://lrclib.net/"


def _shadow_alpha_at(u: float, max_alpha: int) -> int:
    """Smooth two-lobe contact + ambient shadow falloff (zero outer ring)."""
    if u <= 0.0:
        return max_alpha
    if u >= 1.0:
        return 0
    inv = 1.0 - u
    v = 0.34 * (inv ** 4.4) + 0.66 * (inv ** 2.15)
    return max(0, min(255, int(round(max_alpha * v))))


def _shadow_stops(r: float, blur: float, max_alpha: int) -> list[tuple[float, QColor]]:
    """Build smooth gradient stops from rounded-rect tangent center to outer fade."""
    total = r + blur
    if total <= 0.0:
        return [(0.0, QColor(0, 0, 0, max_alpha)), (1.0, QColor(0, 0, 0, 0))]
    t0 = max(0.0, min(0.95, r / total))
    stops: list[tuple[float, QColor]] = [(0.0, QColor(0, 0, 0, max_alpha))]
    if t0 > 0.005:
        stops.append((t0, QColor(0, 0, 0, max_alpha)))
    steps = 16
    for i in range(1, steps):
        u = i / steps
        stops.append((t0 + (1.0 - t0) * u, QColor(0, 0, 0, _shadow_alpha_at(u, max_alpha))))
    stops.append((1.0, QColor(0, 0, 0, 0)))
    return stops


def build_soft_shadow_pixmap(
    win_w: int,
    win_h: int,
    card_rect: QRectF,
    radius: float,
    dpr: float,
    blur: float = 18.0,
    dy: float = 6.0,
    max_alpha: int = 62,
) -> QPixmap:
    """Pre-render a seamless, seam-free 9-slice soft Gaussian drop shadow.

    Rendered with CompositionMode_Source into a cached pixmap (zero overlap
    double-blending) and with the card interior punched out via DestinationOut
    so translucent glass never darkens behind the card body.
    """
    px_w = max(1, int(round(win_w * dpr)))
    px_h = max(1, int(round(win_h * dpr)))
    pm = QPixmap(px_w, px_h)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    sr = card_rect.translated(0.0, dy)
    r = max(1.0, min(radius, sr.width() * 0.5, sr.height() * 0.5))
    total = r + blur
    stops = _shadow_stops(r, blur, max_alpha)

    x0, y0, x1, y1 = sr.left(), sr.top(), sr.right(), sr.bottom()
    lx, rx = x0 + r, x1 - r
    ty, by = y0 + r, y1 - r

    # 1. Four corners (radial SDF from each rounded corner center)
    corners = (
        (QPointF(lx, ty), QRectF(x0 - blur, y0 - blur, total, total)),
        (QPointF(rx, ty), QRectF(rx, y0 - blur, total, total)),
        (QPointF(lx, by), QRectF(x0 - blur, by, total, total)),
        (QPointF(rx, by), QRectF(rx, by, total, total)),
    )
    for center, rect in corners:
        rg = QRadialGradient(center, total)
        rg.setStops(stops)
        p.fillRect(rect, rg)

    # 2. Four straight edges (exact tangent-to-tangent spans, zero corner overlap)
    if rx > lx:
        gt = QLinearGradient(0.0, ty, 0.0, y0 - blur)
        gt.setStops(stops)
        p.fillRect(QRectF(lx, y0 - blur, rx - lx, total), gt)

        gb = QLinearGradient(0.0, by, 0.0, y1 + blur)
        gb.setStops(stops)
        p.fillRect(QRectF(lx, by, rx - lx, total), gb)

    if by > ty:
        gl = QLinearGradient(lx, 0.0, x0 - blur, 0.0)
        gl.setStops(stops)
        p.fillRect(QRectF(x0 - blur, ty, total, by - ty), gl)

        gr = QLinearGradient(rx, 0.0, x1 + blur, 0.0)
        gr.setStops(stops)
        p.fillRect(QRectF(rx, ty, total, by - ty), gr)

    # 3. Inner solid core (covered when card punches out, keeps shifted top seamless)
    if rx > lx and by > ty:
        p.fillRect(QRectF(lx, ty, rx - lx, by - ty), QColor(0, 0, 0, max_alpha))

    # 4. Punch out the actual card silhouette cleanly so even 10% glass stays pure
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    card_path = QPainterPath()
    card_path.addRoundedRect(card_rect, radius, radius)
    p.fillPath(card_path, QColor(0, 0, 0, 255))
    p.end()
    return pm


def build_dithered_wash_image(color: QColor, max_alpha: int, size: int = 256) -> QImage:
    """Create a smooth radial wash QImage with fine per-pixel noise dithering (no rings or blocks)."""
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    cr, cg, cb = color.red(), color.green(), color.blue()
    cx, cy = size * 0.16, size * 0.18
    inv_r = 1.0 / (size * 0.86)
    bits = img.bits()
    bits.setsize(size * size * 4)
    buf = bytearray(size * size * 4)
    idx = 0
    for y in range(size):
        dy = (y - cy) * inv_r
        dy2 = dy * dy
        yh = (y * 668265263) & 0xFFFFFFFF
        for x in range(size):
            dx = (x - cx) * inv_r
            d = math.sqrt(dx * dx + dy2)
            if d >= 1.0:
                a = 0
            else:
                inv = 1.0 - d
                raw = max_alpha * (inv * inv)
                # Fine deterministic white-noise dither in [-0.5, 0.5)
                h = ((x * 374761393) ^ yh) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                noise = ((h ^ (h >> 16)) & 0xFF) / 256.0 - 0.5
                a = int(raw + noise + 0.5)
                if a < 0:
                    a = 0
                elif a > 255:
                    a = 255
            if a:
                # Premultiplied BGRA (little-endian ARGB32_Premultiplied)
                buf[idx] = (cb * a + 127) // 255
                buf[idx + 1] = (cg * a + 127) // 255
                buf[idx + 2] = (cr * a + 127) // 255
                buf[idx + 3] = a
            idx += 4
    bits[:] = buf
    return img


def _resolve_asset(name: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = Path(sys._MEIPASS) / name  # type: ignore[attr-defined]
        if p.exists():
            return p
    return Path(__file__).parent / name


class ToggleSwitch(QPushButton):
    """Minimal iOS/macOS-style pill toggle switch."""

    def __init__(self, checked: bool = False, accent: QColor | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(38, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._accent = QColor(accent) if accent else QColor(232, 213, 181)

    def set_accent(self, accent: QColor) -> None:
        self._accent = QColor(accent)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        checked = self.isChecked()
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        if checked:
            p.setBrush(self._accent)
            p.setPen(Qt.PenStyle.NoPen)
        else:
            p.setBrush(QColor(255, 255, 255, 28))
            p.setPen(QPen(QColor(255, 255, 255, 36), 1.0))
        p.drawRoundedRect(rect, 10.5, 10.5)

        knob_d = 16.0
        kx = self.width() - knob_d - 3.0 if checked else 3.0
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(18, 19, 24) if checked else QColor(246, 244, 240, 235))
        p.drawEllipse(QRectF(kx, 3.0, knob_d, knob_d))
        p.end()


class GlassComboBox(QComboBox):
    """Minimal obsidian-glass combo box with crisp vector chevron."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx = self.width() - 14.0
        cy = self.height() * 0.5
        p.setPen(QPen(QColor(246, 244, 240, 175), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(QPointF(cx - 3.6, cy - 1.6), QPointF(cx, cy + 2.0))
        p.drawLine(QPointF(cx, cy + 2.0), QPointF(cx + 3.6, cy - 1.6))
        p.end()


class SegmentedControl(QWidget):
    """Minimal pill segmented selector."""

    def __init__(self, options: list[tuple[Any, str]], selected: Any, on_change: Callable[[Any], None], accent: QColor) -> None:
        super().__init__()
        self._options = options
        self._selected = selected
        self._on_change = on_change
        self._accent = QColor(accent)
        self._buttons: dict[Any, QPushButton] = {}

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        self.setObjectName("seg_box")

        for val, label in options:
            b = QPushButton(label)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setCheckable(True)
            b.clicked.connect(lambda _chk, v=val: self._select(v))
            layout.addWidget(b)
            self._buttons[val] = b

        self._apply_styles()

    def set_accent(self, accent: QColor) -> None:
        self._accent = QColor(accent)
        self._apply_styles()

    def set_labels(self, label_map: dict[Any, str]) -> None:
        for val, text in label_map.items():
            if val in self._buttons:
                btn = self._buttons[val]
                btn.setText(text)
                btn.updateGeometry()
        self.updateGeometry()
        if self.layout() is not None:
            self.layout().activate()

    def set_selected(self, val: Any) -> None:
        self._selected = val
        self._apply_styles()

    def _select(self, val: Any) -> None:
        if val == self._selected:
            self._buttons[val].setChecked(True)
            return
        self._selected = val
        self._apply_styles()
        self._on_change(val)

    def _apply_styles(self) -> None:
        r, g, b = self._accent.red(), self._accent.green(), self._accent.blue()
        self.setStyleSheet(
            "QWidget#seg_box { background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.08); border-radius: 9px; }"
        )
        for val, btn in self._buttons.items():
            active = val == self._selected
            btn.setChecked(active)
            if active:
                btn.setStyleSheet(
                    f"QPushButton {{ background: rgba({r},{g},{b},0.22); color: rgb({r},{g},{b}); "
                    "border: none; border-radius: 7px; padding: 4px 10px; font-size: 11.5px; font-weight: 600; }"
                )
            else:
                btn.setStyleSheet(
                    "QPushButton { background: transparent; color: rgba(255,255,255,0.68); "
                    "border: none; border-radius: 7px; padding: 4px 10px; font-size: 11.5px; font-weight: 500; }"
                    "QPushButton:hover { color: rgba(255,255,255,0.95); background: rgba(255,255,255,0.06); }"
                )


class SettingsDialog(QWidget):
    """Frameless obsidian glass Settings & About dialog matching Sotto."""

    def __init__(self, controller: Any) -> None:
        super().__init__()
        self._ctrl = controller
        self._lang = controller._lang
        self._accent = QColor(controller._accent)
        self._dragging = False
        self._drag_offset = QPoint()
        self._shadow_cache: QPixmap | None = None
        self._shadow_cache_key: tuple[int, int, float] | None = None
        self._opacity_save_timer = QTimer(self)
        self._opacity_save_timer.setSingleShot(True)
        self._opacity_save_timer.timeout.connect(self._flush_opacity_save)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Dialog
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(460 + SHADOW_PAD * 2, 522 + SHADOW_PAD * 2)
        self.setStyleSheet(
            'QWidget { font-family: "Segoe UI Variable Text", "Segoe UI", '
            '"Microsoft JhengHei UI", "Microsoft YaHei UI", "Yu Gothic UI", '
            '"Malgun Gothic", "PingFang TC", "Hiragino Sans", "Apple SD Gothic Neo", sans-serif; }'
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(SHADOW_PAD + 20, SHADOW_PAD + 16, SHADOW_PAD + 20, SHADOW_PAD + 18)
        root.setSpacing(12)

        # Top header: title + tab switcher + close
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        self._title_lbl = QLabel()
        self._title_lbl.setStyleSheet("color: #F6F4F0; font-size: 14px; font-weight: 650;")
        hdr.addWidget(self._title_lbl)
        hdr.addStretch(1)

        self._tab_bar = SegmentedControl(
            [("general", ""), ("about", "")],
            "general",
            self._switch_tab,
            self._accent,
        )
        hdr.addWidget(self._tab_bar)

        self._btn_close = QPushButton("×")
        self._btn_close.setFixedSize(26, 26)
        self._btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_close.setStyleSheet(
            "QPushButton { background: transparent; color: rgba(255,255,255,0.68); border: none; "
            "border-radius: 7px; font-size: 17px; font-weight: 400; }"
            "QPushButton:hover { background: rgba(220,75,75,0.28); color: #fecaca; }"
        )
        self._btn_close.clicked.connect(self.close)
        hdr.addWidget(self._btn_close)
        root.addLayout(hdr)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: rgba(255,255,255,0.09); border: none;")
        root.addWidget(sep)

        # Stacked content
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_general_page())
        self._stack.addWidget(self._build_about_page())
        root.addWidget(self._stack, 1)

        self.retranslate()
        self.sync_from_controller()

    def _section_label(self) -> QLabel:
        lbl = QLabel()
        lbl.setStyleSheet("color: rgba(255,255,255,0.42); font-size: 10.5px; font-weight: 600; letter-spacing: 0.4px;")
        return lbl

    def _row_label(self) -> QLabel:
        lbl = QLabel()
        lbl.setStyleSheet("color: rgba(246,244,240,0.88); font-size: 12.5px;")
        return lbl

    def _action_btn(self) -> QPushButton:
        b = QPushButton()
        b.setMinimumHeight(28)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setStyleSheet(
            "QPushButton { background: rgba(255,255,255,0.08); color: rgba(246,244,240,0.92); "
            "border: 1px solid rgba(255,255,255,0.10); border-radius: 8px; padding: 5px 12px; font-size: 11.5px; font-weight: 500; }"
            "QPushButton:hover { background: rgba(255,255,255,0.14); color: #ffffff; }"
        )
        return b

    def _build_general_page(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 4, 0, 0)
        v.setSpacing(10)

        self._sec_appearance = self._section_label()
        v.addWidget(self._sec_appearance)

        # Language (sleek obsidian-glass dropdown scales cleanly across all 6 languages)
        r_lang = QHBoxLayout()
        self._lbl_lang = self._row_label()
        r_lang.addWidget(self._lbl_lang)
        r_lang.addStretch(1)
        self._cmb_lang = GlassComboBox()
        self._cmb_lang.setFixedSize(164, 28)
        self._cmb_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        for code, label in LANG_LABELS.items():
            self._cmb_lang.addItem(label, code)
        self._cmb_lang.currentIndexChanged.connect(self._on_lang_combo)
        r_lang.addWidget(self._cmb_lang)
        v.addLayout(r_lang)
        self._apply_combo_style()

        # Opacity slider (smooth 10%–100% live adjustment)
        r_op = QHBoxLayout()
        r_op.setSpacing(10)
        self._lbl_opacity = self._row_label()
        r_op.addWidget(self._lbl_opacity)
        r_op.addStretch(1)
        self._sld_opacity = QSlider(Qt.Orientation.Horizontal)
        self._sld_opacity.setRange(10, 100)
        self._sld_opacity.setSingleStep(1)
        self._sld_opacity.setPageStep(5)
        self._sld_opacity.setFixedWidth(156)
        self._sld_opacity.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sld_opacity.valueChanged.connect(self._on_opacity_slider)
        self._sld_opacity.sliderReleased.connect(self._flush_opacity_save)
        r_op.addWidget(self._sld_opacity)
        self._lbl_opacity_val = QLabel("78%")
        self._lbl_opacity_val.setFixedWidth(36)
        self._lbl_opacity_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._lbl_opacity_val.setStyleSheet("color: rgba(246,244,240,0.78); font-size: 11.5px; font-weight: 600;")
        r_op.addWidget(self._lbl_opacity_val)
        v.addLayout(r_op)
        self._apply_slider_style()

        # Font size
        r_fs = QHBoxLayout()
        self._lbl_fs = self._row_label()
        r_fs.addWidget(self._lbl_fs)
        r_fs.addStretch(1)
        self._seg_fs = SegmentedControl(
            [(0, ""), (1, ""), (2, "")],
            self._ctrl._font_size_idx,
            self._on_font_size,
            self._accent,
        )
        r_fs.addWidget(self._seg_fs)
        v.addLayout(r_fs)

        # Layout mode
        r_md = QHBoxLayout()
        self._lbl_mode = self._row_label()
        r_md.addWidget(self._lbl_mode)
        r_md.addStretch(1)
        self._seg_mode = SegmentedControl(
            [(False, ""), (True, "")],
            self._ctrl._compact,
            self._on_mode,
            self._accent,
        )
        r_md.addWidget(self._seg_mode)
        v.addLayout(r_md)

        v.addSpacing(4)
        self._sec_behavior = self._section_label()
        v.addWidget(self._sec_behavior)

        # Toggles
        self._lbl_ontop, self._sw_ontop = self._add_toggle_row(v, self._ctrl._on_top, self._on_ontop)
        self._lbl_follow, self._sw_follow = self._add_toggle_row(v, self._ctrl._follow_spotify, self._on_follow)
        self._lbl_startup = None
        self._sw_startup = None
        if sys.platform == "win32":
            self._lbl_startup, self._sw_startup = self._add_toggle_row(
                v, self._ctrl._is_startup_checked(), self._on_startup
            )
        self._lbl_lock, self._sw_lock = self._add_toggle_row(v, self._ctrl._click_through, self._on_lock)

        v.addSpacing(4)
        self._sec_sync = self._section_label()
        v.addWidget(self._sec_sync)

        # Sync offset stepper
        r_off = QHBoxLayout()
        self._lbl_offset = self._row_label()
        r_off.addWidget(self._lbl_offset)
        r_off.addStretch(1)
        self._btn_off_minus = self._action_btn()
        self._btn_off_minus.setText("-0.5s")
        self._btn_off_minus.clicked.connect(lambda: self._nudge_offset(-0.5))
        self._btn_off_reset = self._action_btn()
        self._btn_off_reset.setFixedWidth(60)
        self._btn_off_reset.clicked.connect(lambda: self._set_offset(0.0))
        self._btn_off_plus = self._action_btn()
        self._btn_off_plus.setText("+0.5s")
        self._btn_off_plus.clicked.connect(lambda: self._nudge_offset(0.5))
        for b in (self._btn_off_minus, self._btn_off_reset, self._btn_off_plus):
            r_off.addWidget(b)
        v.addLayout(r_off)

        # Utility buttons
        r_util = QHBoxLayout()
        r_util.setSpacing(8)
        self._btn_reset_pos = self._action_btn()
        self._btn_reset_pos.clicked.connect(self._ctrl._reset_position)
        self._btn_clear_cache = self._action_btn()
        self._btn_clear_cache.clicked.connect(self._on_clear_cache)
        r_util.addWidget(self._btn_reset_pos, 1)
        r_util.addWidget(self._btn_clear_cache, 1)
        v.addLayout(r_util)

        v.addStretch(1)
        return page

    def _add_toggle_row(self, parent_layout: QVBoxLayout, checked: bool, cb: Callable[[bool], None]) -> tuple[QLabel, ToggleSwitch]:
        row = QHBoxLayout()
        lbl = self._row_label()
        sw = ToggleSwitch(checked, self._accent)
        sw.clicked.connect(lambda chk: cb(chk))
        row.addWidget(lbl)
        row.addStretch(1)
        row.addWidget(sw)
        parent_layout.addLayout(row)
        return lbl, sw

    def _build_about_page(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 12, 0, 0)
        v.setSpacing(10)

        # Icon + name + tagline
        icon_lbl = QLabel()
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_path = _resolve_asset("app_icon.png")
        if icon_path.exists():
            pm = QPixmap(str(icon_path)).scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            icon_lbl.setPixmap(pm)
        v.addWidget(icon_lbl)

        name_lbl = QLabel("Sotto")
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet("color: #FBF9F5; font-size: 20px; font-weight: 700;")
        v.addWidget(name_lbl)

        self._lbl_version = QLabel()
        self._lbl_version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_version.setStyleSheet("color: rgba(255,255,255,0.44); font-size: 11px;")
        v.addWidget(self._lbl_version)

        self._lbl_tagline = QLabel()
        self._lbl_tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_tagline.setWordWrap(True)
        self._lbl_tagline.setStyleSheet("color: rgba(255,255,255,0.74); font-size: 12.5px;")
        v.addWidget(self._lbl_tagline)

        v.addSpacing(4)
        self._sec_contrib = self._section_label()
        v.addWidget(self._sec_contrib)

        # Contributors card
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; }"
        )
        cv = QVBoxLayout(card)
        cv.setContentsMargins(14, 11, 14, 11)
        cv.setSpacing(4)

        cr = QHBoxLayout()
        author = QLabel("@jacky3520")
        author.setStyleSheet("color: #F6F4F0; font-size: 13px; font-weight: 600; border: none; background: transparent;")
        self._lbl_role = QLabel()
        self._lbl_role.setStyleSheet("color: rgba(255,255,255,0.52); font-size: 11.5px; border: none; background: transparent;")
        cr.addWidget(author)
        cr.addStretch(1)
        cr.addWidget(self._lbl_role)
        cv.addLayout(cr)

        self._lbl_welcome = QLabel()
        self._lbl_welcome.setStyleSheet("color: rgba(255,255,255,0.42); font-size: 11px; border: none; background: transparent;")
        cv.addWidget(self._lbl_welcome)
        v.addWidget(card)

        v.addSpacing(2)
        self._sec_links = self._section_label()
        v.addWidget(self._sec_links)

        links_row = QHBoxLayout()
        links_row.setSpacing(6)
        self._link_btns: list[tuple[QPushButton, str, str]] = []
        for key, url in (
            ("link_github", REPO_URL),
            ("link_releases", RELEASES_URL),
            ("link_issues", ISSUES_URL),
            ("link_lrclib", LRCLIB_URL),
        ):
            b = self._action_btn()
            b.clicked.connect(lambda _chk, u=url: QDesktopServices.openUrl(QUrl(u)))
            links_row.addWidget(b, 1)
            self._link_btns.append((b, key, url))
        v.addLayout(links_row)

        v.addStretch(1)

        self._lbl_license = QLabel()
        self._lbl_license.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_license.setStyleSheet("color: rgba(255,255,255,0.40); font-size: 10.5px;")
        v.addWidget(self._lbl_license)

        self._lbl_disclaimer = QLabel()
        self._lbl_disclaimer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_disclaimer.setWordWrap(True)
        self._lbl_disclaimer.setStyleSheet("color: rgba(255,255,255,0.32); font-size: 10px;")
        v.addWidget(self._lbl_disclaimer)
        return page

    # ------------------------------------------------------------------
    # Handlers & sync
    # ------------------------------------------------------------------
    def _switch_tab(self, tab: str) -> None:
        self._stack.setCurrentIndex(0 if tab == "general" else 1)

    def _on_lang(self, lang: str) -> None:
        self._lang = lang
        self._ctrl.set_language(lang)
        self.retranslate()

    def _apply_combo_style(self) -> None:
        r, g, b = self._accent.red(), self._accent.green(), self._accent.blue()
        self._cmb_lang.setStyleSheet(
            "QComboBox {"
            "  background: rgba(255,255,255,0.07); color: rgba(246,244,240,0.92);"
            "  border: 1px solid rgba(255,255,255,0.10); border-radius: 8px;"
            "  padding: 2px 24px 2px 10px; font-size: 12px; font-weight: 500;"
            "}"
            "QComboBox:hover { background: rgba(255,255,255,0.11); }"
            "QComboBox::drop-down { border: none; width: 22px; background: transparent; }"
            "QComboBox::down-arrow { image: none; width: 0; height: 0; }"
            "QComboBox QAbstractItemView {"
            "  background: #1A1C23; color: rgba(246,244,240,0.92);"
            "  border: 1px solid rgba(255,255,255,0.12); border-radius: 8px;"
            "  padding: 4px; outline: 0; selection-background-color: transparent;"
            "}"
            "QComboBox QAbstractItemView::item {"
            "  padding: 5px 10px; border-radius: 6px; min-height: 22px;"
            "}"
            f"QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {{"
            f"  background: rgba({r},{g},{b},0.22); color: rgb({r},{g},{b});"
            f"}}"
        )

    def _on_lang_combo(self, index: int) -> None:
        code = self._cmb_lang.itemData(index)
        if isinstance(code, str) and code in LANG_LABELS:
            self._on_lang(code)

    def _apply_slider_style(self) -> None:
        r, g, b = self._accent.red(), self._accent.green(), self._accent.blue()
        self._sld_opacity.setStyleSheet(
            "QSlider::groove:horizontal {"
            "  height: 4px; background: rgba(255,255,255,0.14); border-radius: 2px;"
            "}"
            f"QSlider::sub-page:horizontal {{"
            f"  height: 4px; background: rgb({r},{g},{b}); border-radius: 2px;"
            f"}}"
            "QSlider::add-page:horizontal {"
            "  height: 4px; background: rgba(255,255,255,0.12); border-radius: 2px;"
            "}"
            "QSlider::handle:horizontal {"
            "  background: #F6F4F0; border: 1px solid rgba(0,0,0,0.35);"
            "  width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;"
            "}"
            "QSlider::handle:horizontal:hover {"
            "  background: #FFFFFF; width: 16px; height: 16px; margin: -6px 0; border-radius: 8px;"
            "}"
        )

    def _on_opacity_slider(self, val: int) -> None:
        self._lbl_opacity_val.setText(f"{val}%")
        self._ctrl.set_opacity(val / 100.0, save=False)
        self._opacity_save_timer.start(180)

    def _flush_opacity_save(self) -> None:
        self._opacity_save_timer.stop()
        self._ctrl.set_opacity(self._sld_opacity.value() / 100.0, save=True)

    def _on_font_size(self, idx: int) -> None:
        self._ctrl.set_font_size_idx(idx)

    def _on_mode(self, compact: bool) -> None:
        if compact != self._ctrl._compact:
            self._ctrl._toggle_compact()

    def _on_ontop(self, checked: bool) -> None:
        if checked != self._ctrl._on_top:
            self._ctrl._toggle_on_top()

    def _on_follow(self, checked: bool) -> None:
        if checked != self._ctrl._follow_spotify:
            self._ctrl._toggle_follow_spotify()

    def _on_startup(self, checked: bool) -> None:
        self._ctrl._set_startup_from_dialog(checked)
        if self._sw_startup is not None:
            self._sw_startup.setChecked(self._ctrl._is_startup_checked())

    def _on_lock(self, checked: bool) -> None:
        if checked != self._ctrl._click_through:
            self._ctrl._toggle_click_through()

    def _nudge_offset(self, delta: float) -> None:
        self._set_offset(self._ctrl._sync_offset + delta)

    def _set_offset(self, val: float) -> None:
        self._ctrl._sync_offset = round(val, 2)
        self._ctrl._update_active_line()
        self._btn_off_reset.setText(f"{self._ctrl._sync_offset:+.1f}s" if abs(self._ctrl._sync_offset) >= 0.05 else "0.0s")

    def _on_clear_cache(self) -> None:
        self._ctrl.clear_lyrics_cache()
        self._btn_clear_cache.setText(tr(self._lang, "cache_cleared"))
        QTimer.singleShot(1400, lambda: self._btn_clear_cache.setText(tr(self._lang, "btn_clear_cache")))

    def sync_from_controller(self) -> None:
        self._lang = self._ctrl._lang
        self._accent = QColor(self._ctrl._accent)
        idx = self._cmb_lang.findData(self._lang)
        if idx >= 0:
            self._cmb_lang.blockSignals(True)
            self._cmb_lang.setCurrentIndex(idx)
            self._cmb_lang.blockSignals(False)
        pct = int(round(max(0.10, min(1.0, self._ctrl._opacity)) * 100))
        self._sld_opacity.blockSignals(True)
        self._sld_opacity.setValue(pct)
        self._sld_opacity.blockSignals(False)
        self._lbl_opacity_val.setText(f"{pct}%")
        self._seg_fs.set_selected(self._ctrl._font_size_idx)
        self._seg_mode.set_selected(self._ctrl._compact)
        self._sw_ontop.setChecked(self._ctrl._on_top)
        self._sw_follow.setChecked(self._ctrl._follow_spotify)
        self._sw_lock.setChecked(self._ctrl._click_through)
        if self._sw_startup is not None:
            self._sw_startup.setChecked(self._ctrl._is_startup_checked())
        off = self._ctrl._sync_offset
        self._btn_off_reset.setText(f"{off:+.1f}s" if abs(off) >= 0.05 else "0.0s")

        for seg in (self._tab_bar, self._seg_fs, self._seg_mode):
            seg.set_accent(self._accent)
        self._apply_combo_style()
        self._apply_slider_style()
        for sw in (self._sw_ontop, self._sw_follow, self._sw_lock, self._sw_startup):
            if sw is not None:
                sw.set_accent(self._accent)
        self.retranslate()
        self.update()

    def retranslate(self) -> None:
        L = self._lang
        self.setWindowTitle(tr(L, "dlg_title"))
        self._title_lbl.setText(tr(L, "dlg_title"))
        self._tab_bar.set_labels({"general": tr(L, "tab_general"), "about": tr(L, "tab_about")})
        self._sec_appearance.setText(tr(L, "sec_appearance").upper())
        self._lbl_lang.setText(tr(L, "lbl_language"))
        self._lbl_opacity.setText(tr(L, "lbl_opacity"))
        self._lbl_fs.setText(tr(L, "lbl_font_size"))
        self._seg_fs.set_labels({0: tr(L, "font_small"), 1: tr(L, "font_medium"), 2: tr(L, "font_large")})
        self._lbl_mode.setText(tr(L, "lbl_mode"))
        self._seg_mode.set_labels({False: tr(L, "mode_expanded"), True: tr(L, "mode_compact")})
        self._sec_behavior.setText(tr(L, "sec_behavior").upper())
        self._lbl_ontop.setText(tr(L, "lbl_ontop"))
        self._lbl_follow.setText(tr(L, "lbl_follow"))
        if self._lbl_startup is not None:
            self._lbl_startup.setText(tr(L, "lbl_startup"))
        self._lbl_lock.setText(tr(L, "lbl_lock"))
        self._sec_sync.setText(tr(L, "sec_sync").upper())
        self._lbl_offset.setText(tr(L, "lbl_offset"))
        self._btn_reset_pos.setText(tr(L, "btn_reset_pos"))
        self._btn_clear_cache.setText(tr(L, "btn_clear_cache"))
        self._lbl_version.setText(tr(L, "about_version"))
        self._lbl_tagline.setText(tr(L, "about_tagline"))
        self._sec_contrib.setText(tr(L, "about_contributors").upper())
        self._lbl_role.setText(tr(L, "about_creator"))
        self._lbl_welcome.setText(tr(L, "about_welcome"))
        self._sec_links.setText(tr(L, "about_links").upper())
        for btn, key, _ in self._link_btns:
            btn.setText(tr(L, key))
        self._lbl_license.setText(tr(L, "about_license"))
        self._lbl_disclaimer.setText(tr(L, "about_disclaimer"))
        for idx in range(self._stack.count()):
            pg = self._stack.widget(idx)
            if pg is not None and pg.layout() is not None:
                pg.layout().invalidate()
                pg.layout().activate()
        if self.layout() is not None:
            self.layout().invalidate()
            self.layout().activate()

    # ------------------------------------------------------------------
    # Painting & Dragging
    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cr = QRectF(SHADOW_PAD, SHADOW_PAD, self.width() - SHADOW_PAD * 2, self.height() - SHADOW_PAD * 2)
        rad = 20.0
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), round(dpr, 2))
        if self._shadow_cache is None or self._shadow_cache_key != key:
            self._shadow_cache = build_soft_shadow_pixmap(
                self.width(), self.height(), cr, rad, dpr, blur=21.0, dy=2.5, max_alpha=54
            )
            self._shadow_cache_key = key
        p.drawPixmap(0, 0, self._shadow_cache)

        grad = QLinearGradient(cr.topLeft(), cr.bottomLeft())
        grad.setColorAt(0.0, QColor(22, 23, 29, 246))
        grad.setColorAt(1.0, QColor(13, 14, 18, 244))
        p.setBrush(grad)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(cr, rad, rad)

        rim = QLinearGradient(cr.topLeft(), cr.bottomLeft())
        rim.setColorAt(0.0, QColor(255, 255, 255, 44))
        rim.setColorAt(1.0, QColor(255, 255, 255, 16))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(rim, 1.0))
        p.drawRoundedRect(cr.adjusted(0.5, 0.5, -0.5, -0.5), rad - 0.5, rad - 0.5)
        p.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
        super().mouseReleaseEvent(event)
