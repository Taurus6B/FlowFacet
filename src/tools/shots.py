"""重新生成 docs/ 下的界面截图（演示数据，便于一次看清所有功能）。

用法：
    python tools/shots.py            # 生成浅色主题的总览/排行/趋势/详情/设置五张
    python tools/shots.py dark       # 生成深色主题的一套（文件名带 -dark）
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, QSize                           # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea            # noqa: E402

from app.collector.service import CollectorService                 # noqa: E402
from app.core.config import AppConfig                              # noqa: E402
from app.stats.aggregator import StatsService                      # noqa: E402
from app.stats.exporter import ReportExporter                      # noqa: E402
from app.storage.database import Database                          # noqa: E402
from app.storage.repository import TrafficRepository               # noqa: E402
from app.ui.context import UiContext                              # noqa: E402
from app.ui.main_window import MainWindow, _app_icon               # noqa: E402
from app.ui.theme import apply_theme, app_font                     # noqa: E402

DOCS = ROOT / "docs"


def main() -> int:
    theme = "dark" if "dark" in [a.lower() for a in sys.argv[1:]] else "light"
    suffix = "-dark" if theme == "dark" else ""

    tmp = Path(tempfile.mkdtemp(prefix="flshots_"))
    cfg = AppConfig.load(tmp)
    cfg.collector_mode = "demo"
    cfg.theme = theme
    cfg.save()
    db = Database(cfg.db_path)
    repo = TrafficRepository(db)
    stats = StatsService(repo)
    svc = CollectorService(db, cfg)

    app = QApplication([])
    app.setWindowIcon(_app_icon())
    app.setFont(app_font(10))
    apply_theme(app, theme)

    ctx = UiContext(config=cfg, db=db, repo=repo, stats=stats,
                    exporter=ReportExporter(stats), service=svc,
                    source_label=lambda: "演示数据（合成）")

    # 让采集器把 60 多天合成历史灌进库，状态栏才会显示「演示模式」
    svc.start()
    for _ in range(40):
        app.processEvents()
    svc.flush_now()
    for _ in range(20):
        app.processEvents()

    win = MainWindow(ctx)
    win.resize(1240, 820)
    win.show()
    for _ in range(30):
        app.processEvents()

    def shot(name: str, page: int, app_id: int | None = None):
        win._set_page(page, force=True)
        if app_id is not None:
            win.detail.show_app(app_id, win._range)
        for _ in range(25):
            app.processEvents()
        path = DOCS / f"preview-{name}{suffix}.png"
        win.grab().save(str(path))
        print("saved", path.name, QSize(win.width(), win.height()).toTuple())

    rows = repo.app_rows(win._range.start, win._range.end, limit=1)
    top_id = getattr(rows[0], "app_id", None) if rows else None

    shot("overview", 0)
    shot("ranking", 1)
    shot("trend", 2)
    if top_id is not None:
        shot("detail", 3, top_id)
    shot("settings", 4)

    # 设置页下半部分：外观（皮肤）/ 窗口与托盘 / 统计口径
    win._set_page(4, force=True)
    for _ in range(10):
        app.processEvents()
    area = win.settings.findChild(QScrollArea)
    if area is not None:
        bar = area.verticalScrollBar()
        # 滚到「外观」卡片完整露出来的位置（再往上留一点上下文）
        top = win.settings.theme_seg.mapTo(area.widget(), QPoint(0, 0)).y()
        bar.setValue(max(0, min(bar.maximum(), top - 210)))
        for _ in range(20):
            app.processEvents()
        path = DOCS / f"preview-settings-theme{suffix}.png"
        win.grab().save(str(path))
        print("saved", path.name, QSize(win.width(), win.height()).toTuple())

    svc.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
