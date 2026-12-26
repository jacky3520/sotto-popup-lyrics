"""Smoked-obsidian glass Settings & About dialog for Sotto."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable

from PyQt6.QtCore import QPoint, QRectF, Qt, QTimer, QUrl
from PyQt6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from i18n import LANG_LABELS, tr

SHADOW_PAD = 16
REPO_URL = "https://github.com/jacky3520/sotto-popup-lyrics"
RELEASES_URL = "https://github.com/jacky3520/sotto-popup-lyrics/releases"
ISSUES_URL = "https://github.com/jacky3520/sotto-popup-lyrics/issues"
LRCLIB_URL = "https://lrclib.net/"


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
                self._buttons[val].setText(text)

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

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Dialog
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(428 + SHADOW_PAD * 2, 518 + SHADOW_PAD * 2)
        self.setStyleSheet('QWidget { font-family: "Segoe UI Variable Text", "Segoe UI", "Microsoft JhengHei UI", "Microsoft YaHei UI", "PingFang TC", sans-serif; }')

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

        # Language
        r_lang = QHBoxLayout()
        self._lbl_lang = self._row_label()
        r_lang.addWidget(self._lbl_lang)
        r_lang.addStretch(1)
        self._seg_lang = SegmentedControl(
            [(k, label) for k, label in LANG_LABELS.items()],
            self._lang,
            self._on_lang,
            self._accent,
        )
        r_lang.addWidget(self._seg_lang)
        v.addLayout(r_lang)

        # Opacity
        r_op = QHBoxLayout()
        self._lbl_opacity = self._row_label()
        r_op.addWidget(self._lbl_opacity)
        r_op.addStretch(1)
        self._seg_opacity = SegmentedControl(
            [(0, "78%"), (1, "90%"), (2, "62%"), (3, "44%")],
            self._ctrl._opacity_idx,
            self._on_opacity,
            self._accent,
        )
        r_op.addWidget(self._seg_opacity)
        v.addLayout(r_op)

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

    def _on_opacity(self, idx: int) -> None:
        self._ctrl.set_opacity_idx(idx)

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
        self._seg_lang.set_selected(self._lang)
        self._seg_opacity.set_selected(self._ctrl._opacity_idx)
        self._seg_fs.set_selected(self._ctrl._font_size_idx)
        self._seg_mode.set_selected(self._ctrl._compact)
        self._sw_ontop.setChecked(self._ctrl._on_top)
        self._sw_follow.setChecked(self._ctrl._follow_spotify)
        self._sw_lock.setChecked(self._ctrl._click_through)
        if self._sw_startup is not None:
            self._sw_startup.setChecked(self._ctrl._is_startup_checked())
        off = self._ctrl._sync_offset
        self._btn_off_reset.setText(f"{off:+.1f}s" if abs(off) >= 0.05 else "0.0s")

        for seg in (self._tab_bar, self._seg_lang, self._seg_opacity, self._seg_fs, self._seg_mode):
            seg.set_accent(self._accent)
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

    # ------------------------------------------------------------------
    # Painting & Dragging
    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cr = QRectF(SHADOW_PAD, SHADOW_PAD, self.width() - SHADOW_PAD * 2, self.height() - SHADOW_PAD * 2)
        rad = 20.0

        for expand, alpha, dy in ((12.0, 18, 8.0), (6.0, 28, 4.0), (2.0, 42, 1.5)):
            sr = cr.adjusted(-expand, -expand + dy, expand, expand + dy)
            sp = QPainterPath()
            sp.addRoundedRect(sr, rad + expand * 0.6, rad + expand * 0.6)
            p.fillPath(sp, QColor(0, 0, 0, alpha))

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
