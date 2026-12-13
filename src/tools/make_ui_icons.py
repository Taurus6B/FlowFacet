"""生成界面用的小图标（下拉箭头），供样式表 image: url() 引用。

QSS 里的 image 只能指向磁盘文件，所以这里把箭头画成 PNG 存到
src/assets/ui/ 下；打包时整个 assets 目录一起进 exe。
颜色取中性灰，浅色/深色主题下都能看清。

用法：
    python src/tools/make_ui_icons.py
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt                     # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPixmap  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "assets" / "ui"
SIZE = 36          # 3 倍图，QSS 里按 11px 显示
COLOR = "#8A93A6"


def chevron(name: str, up: bool) -> Path:
    pix = QPixmap(SIZE, SIZE)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(COLOR))
    pen.setWidthF(4.0)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    y_top, y_bottom = (22.0, 13.0) if up else (14.0, 23.0)
    p.drawPolyline([QPointF(9, y_top), QPointF(18, y_bottom), QPointF(27, y_top)])
    p.end()
    path = OUT / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(path))
    return path


def check(name: str, color: str) -> Path:
    """勾选框对勾：底色由主题的 primary 决定，所以浅色/深色各一张。"""
    pix = QPixmap(SIZE, SIZE)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(6.5)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.drawPolyline([QPointF(9, 19), QPointF(16, 26), QPointF(28, 12)])
    p.end()
    path = OUT / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(path))
    return path


def main() -> int:
    app = QGuiApplication([])                   # QPixmap 需要先有 GUI 应用实例
    for name, up in (("chevron-down", False), ("chevron-up", True)):
        print("saved", chevron(name, up))
    print("saved", check("check-on-light", "#FFFFFF"))
    print("saved", check("check-on-dark", "#0B1220"))
    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
