"""界面模块 —— 视觉主题（浅色 / 深色 / 跟随系统）。

统一色板与字号，所有控件通过 objectName / 属性选择器取样式，
保证 5 个页面视觉一致。

色板都放在 PALETTES 里，模块级字典 C 是「当前生效」的那一份：
切换主题时原地清空再写入（C.clear() / C.update()），因此所有
`C["xxx"]` 取色的控件与自绘图表都不用改，重建界面后自然拿到新颜色。
"""
from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QColor, QFont, QPalette

from ..core.config import THEME_LABELS, THEME_MODES, resource_path

# ---------------------------------------------------------------------- 色板
LIGHT = {
    "bg": "#F4F6FA",
    "card": "#FFFFFF",
    "border": "#E6EAF2",
    "border_strong": "#D6DCEC",
    "border_hover": "#C4CEE6",
    "text": "#1A2130",
    "muted": "#6B7688",
    "faint": "#9AA4B8",
    "primary": "#3B6BF5",
    "primary_dark": "#2C55CC",
    "primary_soft": "#EDF2FF",
    "on_primary": "#FFFFFF",
    "up": "#FFA53B",
    "down": "#3B6BF5",
    "ok": "#12A594",
    "warn": "#E8A33D",
    "danger": "#E5484D",
    "gray_bar": "#C7CEDD",
    "grid": "#EFF2F8",
    "track": "#F2F5FB",
    "hover_soft": "#F3F6FD",
    "row_hover": "#F7F9FE",
    "tag_bg": "#F1F3F8",
    "glyph_bg": "#F0F3FA",
    "ok_soft": "#E7F7F3",
    "warn_soft": "#FCF3E3",
    "warn_text": "#B9812B",
    "danger_soft": "#FDEEEE",
    "danger_border": "#F3C9CA",
    "notice_bg": "#FFF8EA",
    "notice_border": "#F6E3BE",
    "notice_text": "#8A6118",
    "notice_btn_bg": "#FFFDF7",
    "notice_btn_border": "#E4C88A",
    "tooltip_bg": "#1F2735",
    "tooltip_text": "#FFFFFF",
}

DARK = {
    "bg": "#11151C",
    "card": "#1A202B",
    "border": "#262E3B",
    "border_strong": "#333D4D",
    "border_hover": "#46536A",
    "text": "#E6EBF4",
    "muted": "#9BA6B8",
    "faint": "#6C7789",
    "primary": "#5B85FF",
    "primary_dark": "#7BA1FF",          # 深色下「变亮」才是 hover 的方向
    "primary_soft": "#1E2A44",
    "on_primary": "#0B1220",            # 亮蓝底上用深色字，对比度比白字高
    "up": "#FFB259",
    "down": "#5B85FF",
    "ok": "#2EC4AE",
    "warn": "#F0B24A",
    "danger": "#FF6B70",
    "gray_bar": "#414B5E",
    "grid": "#232B38",
    "track": "#222A38",
    "hover_soft": "#1F2735",
    "row_hover": "#1F2735",
    "tag_bg": "#232B38",
    "glyph_bg": "#1F2735",
    "ok_soft": "#13322E",
    "warn_soft": "#3A2E17",
    "warn_text": "#F0B24A",
    "danger_soft": "#3A1E20",
    "danger_border": "#5A2C2E",
    "notice_bg": "#2E2718",
    "notice_border": "#4A3D20",
    "notice_text": "#F0C878",
    "notice_btn_bg": "#3A3120",
    "notice_btn_border": "#6B5730",
    "tooltip_bg": "#2B3444",
    "tooltip_text": "#E9EEF7",
}

PALETTES = {"light": LIGHT, "dark": DARK}

_current_mode = "system"        # 配置里的选择：light / dark / system
_resolved = "light"             # 实际生效：light / dark
C: dict[str, str] = dict(LIGHT)


# ---------------------------------------------------------------------- 取色
def qcolor(name: str, alpha: int | None = None) -> QColor:
    """按色板键或十六进制色值取颜色，可附加透明度。"""
    value = C.get(name, name) if isinstance(name, str) else C["text"]
    c = QColor(value)
    if not c.isValid():
        c = QColor(C["text"])
    if alpha is not None:
        c.setAlpha(alpha)
    return c


def app_font(size: int = 10, weight: int = 400) -> QFont:
    f = QFont("Microsoft YaHei UI", size)
    if not f.exactMatch():
        f = QFont("Microsoft YaHei", size)
    f.setWeight(QFont.Weight.Normal if weight < 500 else QFont.Weight.DemiBold)
    return f


# ---------------------------------------------------------------------- 主题
def system_scheme() -> str:
    """Windows 当前的浅色/深色偏好（拿不到就退回 Qt 的判断，再不行按浅色）。"""
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            ) as key:
                light, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if int(light) else "dark"
        except (OSError, ValueError):
            pass
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication

        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorScheme"):
            return "dark" if hints.colorScheme() == Qt.ColorScheme.Dark else "light"
    except Exception:            # pragma: no cover - 仅极端环境
        pass
    return "light"


def resolve(mode: str) -> str:
    """把配置值解析成实际生效的 light / dark。"""
    mode = mode if mode in THEME_MODES else "system"
    return system_scheme() if mode == "system" else mode


def current_mode() -> str:
    return _current_mode


def resolved_mode() -> str:
    return _resolved


def is_dark() -> bool:
    return _resolved == "dark"


def build_palette(name: str) -> QPalette:
    """按色板生成 QPalette：原生对话框、菜单、滚动条等跟着一起变。"""
    p = PALETTES.get(name, LIGHT)
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(p["bg"]))
    pal.setColor(QPalette.WindowText, QColor(p["text"]))
    pal.setColor(QPalette.Base, QColor(p["card"]))
    pal.setColor(QPalette.AlternateBase, QColor(p["bg"]))
    pal.setColor(QPalette.Text, QColor(p["text"]))
    pal.setColor(QPalette.Button, QColor(p["card"]))
    pal.setColor(QPalette.ButtonText, QColor(p["text"]))
    pal.setColor(QPalette.BrightText, QColor(p["danger"]))
    pal.setColor(QPalette.Highlight, QColor(p["primary"]))
    pal.setColor(QPalette.HighlightedText, QColor(p["on_primary"]))
    pal.setColor(QPalette.ToolTipBase, QColor(p["tooltip_bg"]))
    pal.setColor(QPalette.ToolTipText, QColor(p["tooltip_text"]))
    pal.setColor(QPalette.PlaceholderText, QColor(p["faint"]))
    pal.setColor(QPalette.Link, QColor(p["primary"]))
    pal.setColor(QPalette.Light, QColor(p["border"]))
    pal.setColor(QPalette.Midlight, QColor(p["border"]))
    pal.setColor(QPalette.Mid, QColor(p["border_strong"]))
    pal.setColor(QPalette.Dark, QColor(p["faint"]))
    for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
        pal.setColor(QPalette.Disabled, role, QColor(p["faint"]))
    return pal


def apply_theme(app, mode: str) -> str:
    """套用主题并返回实际生效的 light / dark。

    统一使用 Fusion 样式：它会老老实实按 QPalette 画滚动条、勾选框、
    下拉箭头；Windows 原生样式在深色下会把这些元素画成浅色小块。
    """
    global _current_mode, _resolved
    _current_mode = mode if mode in THEME_MODES else "system"
    _resolved = resolve(_current_mode)
    C.clear()
    C.update(PALETTES[_resolved])
    if app is not None:
        app.setStyle("Fusion")
        app.setPalette(build_palette(_resolved))
        app.setStyleSheet(stylesheet())
    return _resolved


def theme_label(mode: str | None = None) -> str:
    return THEME_LABELS.get(mode or _current_mode, "跟随系统")


# ------------------------------------------------- Windows 深色标题栏（可选）
def apply_window_frame(widget) -> None:
    """让 Windows 的标题栏跟随暗色（Win10 1809+ 的 DWM 私有属性）。

    纯外观增强：调用失败（系统太旧、非 Windows）就保持系统默认标题栏。
    """
    if sys.platform != "win32" or widget is None:
        return
    try:
        import ctypes

        hwnd = int(widget.winId())
        if not hwnd:
            return
        value = ctypes.c_int(1 if _resolved == "dark" else 0)
        dwm = ctypes.windll.dwmapi
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE（Win10 20H1+），19 = 早期内部编号
        for attr in (20, 19):
            if dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value),
                                         ctypes.sizeof(value)) == 0:
                break
    except Exception:            # pragma: no cover - 纯外观，不因它影响启动
        pass


class _FrameFilter(QObject):
    """给弹出的对话框补上深色标题栏（主窗口自己单独调一次即可）。"""

    def eventFilter(self, obj, event):  # noqa: N802
        if event.type() == QEvent.Show:
            try:
                from PySide6.QtWidgets import QDialog

                if isinstance(obj, QDialog):
                    apply_window_frame(obj)
            except Exception:    # pragma: no cover
                pass
        return False


_FRAME_FILTER: _FrameFilter | None = None


def install_frame_theming(app) -> None:
    """安装一次全局事件过滤器，让后续弹出的对话框也用暗色标题栏。"""
    global _FRAME_FILTER
    if _FRAME_FILTER is None and app is not None:
        _FRAME_FILTER = _FrameFilter()
        app.installEventFilter(_FRAME_FILTER)


# ---------------------------------------------------------------------- 样式表
def _icon_url(name: str) -> str:
    """把 assets/ui 下的箭头图标转成 QSS 能用的 url()。

    资源缺失时退回 none，让控件自己画（丑一点，但不会崩）；同时记一条日志，
    免得打包漏带资源时只能靠肉眼发现箭头没了。
    """
    path = resource_path("assets", "ui", f"{name}.png")
    if path.exists():
        return f"url({path.as_posix()})"
    logging.getLogger("app").warning("界面图标缺失：%s（该控件回退为无箭头）", path)
    return "none"


def stylesheet() -> str:
    p = C
    up_icon = _icon_url("chevron-up")
    down_icon = _icon_url("chevron-down")
    check_icon = _icon_url("check-on-dark" if _resolved == "dark" else "check-on-light")
    return f"""
* {{ outline: none; }}
QWidget {{
    color: {p['text']};
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 13px;
}}
QMainWindow, #root {{ background: {p['bg']}; }}

/* ---------- 侧边栏 ---------- */
#sidebar {{ background: {p['card']}; border-right: 1px solid {p['border']}; }}
#brand {{ font-size: 15px; font-weight: 600; color: {p['text']}; }}
#brandSub {{ font-size: 11px; color: {p['faint']}; }}
#navBtn {{
    text-align: left;
    padding: 9px 14px;
    border: none;
    border-radius: 9px;
    background: transparent;
    color: {p['muted']};
    font-size: 13px;
}}
#navBtn:hover {{ background: {p['primary_soft']}; color: {p['primary']}; }}
#navBtn[active="true"] {{
    background: {p['primary_soft']};
    color: {p['primary']};
    font-weight: 600;
}}
#navGroup {{ color: {p['faint']}; font-size: 11px; padding-left: 14px; }}

/* ---------- 卡片 ---------- */
#card {{
    background: {p['card']};
    border: 1px solid {p['border']};
    border-radius: 12px;
}}
#cardTitle {{ font-size: 14px; font-weight: 600; }}
#cardSub {{ font-size: 12px; color: {p['muted']}; }}

/* ---------- 侧栏底部状态卡（可点击切换采集模式） ---------- */
#statusCard {{
    background: {p['card']};
    border: 1px solid {p['border']};
    border-radius: 12px;
}}
#statusCard:hover {{
    background: {p['primary_soft']};
    border-color: {p['primary']};
}}
#statusCardTitle {{ font-size: 12px; font-weight: 600; color: {p['text']}; }}
#statusCardSub {{ font-size: 11px; color: {p['faint']}; }}
#statusCardHint {{ font-size: 10px; color: {p['faint']}; }}
#kpiLabel {{ font-size: 12px; color: {p['muted']}; }}
#kpiValue {{ font-size: 22px; font-weight: 600; }}
#kpiSub {{ font-size: 11px; color: {p['faint']}; }}
#muted {{ color: {p['muted']}; }}
#faint {{ color: {p['faint']}; font-size: 12px; }}
#h1 {{ font-size: 19px; font-weight: 600; }}
#h2 {{ font-size: 15px; font-weight: 600; }}

/* ---------- 按钮 ---------- */
QPushButton {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 6px 14px;
    color: {p['text']};
}}
QPushButton:hover {{ border-color: {p['primary']}; color: {p['primary']}; }}
QPushButton:pressed {{ background: {p['primary_soft']}; }}
QPushButton#primary {{
    background: {p['primary']};
    border: 1px solid {p['primary']};
    color: {p['on_primary']};
    font-weight: 600;
}}
QPushButton#primary:hover {{ background: {p['primary_dark']}; border-color: {p['primary_dark']}; }}
QPushButton#ghost {{ background: transparent; border: 1px solid transparent; color: {p['muted']}; }}
QPushButton#ghost:hover {{ background: {p['primary_soft']}; color: {p['primary']}; }}

/* ---------- 弹出菜单 ---------- */
QMenu {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 24px 7px 24px;
    border-radius: 6px;
    color: {p['text']};
    font-size: 12px;
}}
QMenu::item:selected {{
    background: {p['primary_soft']};
    color: {p['primary']};
}}
QMenu::item:disabled {{ color: {p['faint']}; }}
QMenu::separator {{
    height: 1px;
    background: {p['border']};
    margin: 5px 8px;
}}
QMenu::indicator {{
    width: 13px;
    height: 13px;
    left: 5px;
}}
QMenu::indicator:checked {{
    background: {p['primary']};
    border-radius: 6px;
}}
QPushButton#seg {{
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 5px 11px;
    background: {p['card']};
    color: {p['muted']};
}}
QPushButton#seg[active="true"] {{
    background: {p['primary']};
    border-color: {p['primary']};
    color: {p['on_primary']};
    font-weight: 600;
}}
QPushButton#danger {{ color: {p['danger']}; border-color: {p['danger_border']}; }}
QPushButton#danger:hover {{ background: {p['danger_soft']}; border-color: {p['danger']}; }}

/* ---------- 输入 ---------- */
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    padding: 5px 9px;
    min-height: 20px;
    selection-background-color: {p['primary']};
    selection-color: {p['on_primary']};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border-color: {p['primary']};
}}
QLineEdit::placeholder {{ color: {p['faint']}; }}
QComboBox::drop-down {{
    border: none;
    width: 22px;
    subcontrol-origin: padding;
    subcontrol-position: center right;
}}
QComboBox::down-arrow {{ image: {down_icon}; width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
    selection-background-color: {p['primary_soft']};
    selection-color: {p['primary']};
    padding: 4px;
    outline: none;
}}

/* 数字框 / 日期框：把步进按钮收进边框里，箭头用自绘图标（浅深两色通吃） */
QSpinBox, QDateEdit {{ padding-right: 22px; }}
QSpinBox::up-button, QDateEdit::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    border: none;
    border-left: 1px solid {p['border']};
    border-top-right-radius: 7px;
    background: transparent;
}}
QSpinBox::down-button, QDateEdit::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    border: none;
    border-left: 1px solid {p['border']};
    border-bottom-right-radius: 7px;
    background: transparent;
}}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background: {p['primary_soft']};
}}
QSpinBox::up-arrow, QDateEdit::up-arrow {{ image: {up_icon}; width: 9px; height: 9px; }}
QSpinBox::down-arrow, QDateEdit::down-arrow {{ image: {down_icon}; width: 9px; height: 9px; }}
QSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off,
QSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off {{ image: none; }}
QDateEdit::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 22px;
    border: none;
    background: transparent;
}}
QDateEdit::down-arrow {{ image: {down_icon}; width: 10px; height: 10px; }}
QCheckBox {{ spacing: 7px; color: {p['text']}; }}
QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid {p['border_strong']};
    border-radius: 4px;
    background: {p['card']};
}}
QCheckBox::indicator:hover {{ border-color: {p['primary']}; }}
QCheckBox::indicator:checked {{
    border: 1px solid {p['primary']};
    background: {p['primary']};
    image: {check_icon};
}}
QCheckBox::indicator:disabled {{
    border-color: {p['border']};
    background: {p['bg']};
}}

/* ---------- 应用选择器（详情页） ---------- */
QFrame#picker {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 8px;
}}
QFrame#picker:hover {{ border-color: {p['border_hover']}; }}
QFrame#picker[open="true"] {{ border-color: {p['primary']}; }}
#pickerName {{ font-size: 13px; }}
#pickerTotal {{ font-size: 12px; color: {p['muted']}; }}
#pickerArrow {{ font-size: 10px; color: {p['faint']}; }}
QFrame#pickerPopup {{
    background: {p['card']};
    border: 1px solid {p['border_strong']};
    border-radius: 10px;
}}
QLineEdit#pickerSearch {{ padding: 5px 9px; font-size: 12px; }}
QListWidget#pickerList {{ background: transparent; border: none; outline: none; }}
QListWidget#pickerList::item {{ border-radius: 6px; }}
QListWidget#pickerList::item:hover {{ background: {p['hover_soft']}; }}
QListWidget#pickerList::item:selected {{ background: {p['primary_soft']}; }}
#pickerRowName {{ font-size: 13px; }}
#pickerRowTag {{ font-size: 11px; color: {p['faint']}; }}
#pickerRowTotal {{ font-size: 12px; color: {p['muted']}; }}
#pickerHint {{ color: {p['faint']}; font-size: 12px; padding: 14px 0; }}

/* ---------- 排除应用选择窗口 ---------- */
QListWidget#exclList {{
    background: {p['card']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget#exclList::item {{ border-radius: 6px; }}
QListWidget#exclList::item:hover {{ background: {p['hover_soft']}; }}
QListWidget#exclList::item:selected {{ background: {p['primary_soft']}; }}
#exclName {{ font-size: 13px; color: {p['text']}; }}
#exclKey {{ font-size: 11px; color: {p['faint']}; }}
#exclTotal {{ font-size: 12px; color: {p['muted']}; }}
#exclTag {{
    font-size: 11px;
    color: {p['faint']};
    background: {p['tag_bg']};
    border-radius: 4px;
    padding: 1px 5px;
}}
#exclHint {{ color: {p['faint']}; font-size: 12px; padding: 12px 0; }}

/* ---------- 表格 ---------- */
QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    selection-background-color: {p['primary_soft']};
    selection-color: {p['text']};
}}
QTableWidget::item {{ padding: 0px 8px; border-bottom: 1px solid {p['grid']}; }}
QTableWidget::item:selected {{ background: {p['primary_soft']}; }}
QHeaderView::section {{
    background: {p['card']};
    color: {p['muted']};
    border: none;
    border-bottom: 1px solid {p['border']};
    padding: 7px 8px;
    font-size: 12px;
    font-weight: 600;
}}
QTableCornerButton::section {{ background: {p['card']}; border: none; }}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px; }}
QScrollBar::handle:vertical {{
    background: {p['gray_bar']}; border-radius: 4px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: {p['faint']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 9px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p['gray_bar']}; border-radius: 4px; min-width: 30px; }}

/* ---------- 日历（自定义周期） ---------- */
QCalendarWidget QWidget#qt_calendar_navigationbar {{
    background: {p['card']};
    border-bottom: 1px solid {p['border']};
}}
QCalendarWidget QAbstractItemView {{
    background: {p['card']};
    color: {p['text']};
    selection-background-color: {p['primary']};
    selection-color: {p['on_primary']};
    outline: none;
}}
QCalendarWidget QToolButton {{
    color: {p['text']};
    background: transparent;
    border: none;
    padding: 3px 6px;
}}
QCalendarWidget QToolButton:hover {{ background: {p['primary_soft']}; color: {p['primary']}; }}
QCalendarWidget QSpinBox {{ min-width: 54px; }}

/* ---------- 其它 ---------- */
QScrollArea {{ background: transparent; border: none; }}
QToolTip {{
    background: {p['tooltip_bg']};
    color: {p['tooltip_text']};
    border: none;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
}}
#statusBar {{ background: {p['card']}; border-top: 1px solid {p['border']}; }}
#divider {{ background: {p['border']}; }}
QDialog {{ background: {p['bg']}; }}
"""
