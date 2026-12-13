"""自检：v1.2 的两件事 —— 60 天周期 + 皮肤切换。

跑法：
    python src/tools/_selftest_v12.py

只读临时目录里的演示库，不碰正式数据。
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication                        # noqa: E402

from app.collector.simulator import SimulatorCollector             # noqa: E402
from app.collector.service import CollectorService                 # noqa: E402
from app.core.config import AppConfig                              # noqa: E402
from app.core.daterange import MAX_RANGE_DAYS_DEFAULT, DateRange, RangeError  # noqa: E402
from app.stats.aggregator import StatsService                      # noqa: E402
from app.stats.exporter import ReportExporter                      # noqa: E402
from app.storage.database import Database                          # noqa: E402
from app.storage.repository import TrafficRepository               # noqa: E402
from app.ui import theme as theme_mod                              # noqa: E402
from app.ui.context import UiContext                               # noqa: E402
from app.ui.main_window import MainWindow                          # noqa: E402

ok, fail = [], []


def check(name, cond, extra=""):
    (ok if cond else fail).append(name)
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"  [{extra}]" if extra else ""))


def pump(app, times: int = 6):
    for _ in range(times):
        app.processEvents()


def main() -> int:
    print("[1] 周期上限常量与校验")
    check("上限常量为 60", MAX_RANGE_DAYS_DEFAULT == 60, str(MAX_RANGE_DAYS_DEFAULT))
    sixty = DateRange.last_days(60)
    sixty.validate(max_days=MAX_RANGE_DAYS_DEFAULT)
    check("60 天区间合法", True)
    try:
        DateRange.last_days(61).validate(max_days=MAX_RANGE_DAYS_DEFAULT)
        check("61 天应被拒绝", False)
    except RangeError:
        check("61 天被拒绝", True)

    print("[2] 旧配置（max_range_days=31）自动升级")
    tmp = Path(tempfile.mkdtemp(prefix="flv12_"))
    (tmp / "config.json").write_text(
        '{"max_range_days": 31, "retention_days": 31, "default_range_days": 30,'
        ' "theme": "light"}', encoding="utf-8")
    cfg = AppConfig.load(tmp)
    check("max_range_days 升级为 60", cfg.max_range_days == 60, str(cfg.max_range_days))
    check("保留天数不小于 60", cfg.retention_days >= 60, str(cfg.retention_days))
    check("旧皮肤设置保留", cfg.theme == "light", cfg.theme)

    print("[3] 演示库 + 主窗口")
    cfg = AppConfig.load(tmp)
    cfg.collector_mode = "demo"
    cfg.theme = "light"
    cfg.save()
    db = Database(cfg.db_path)
    repo = TrafficRepository(db)
    stats = StatsService(repo)
    seeded = SimulatorCollector(cfg).seed_history(db, days=MAX_RANGE_DAYS_DEFAULT + 2)
    check("演示历史已灌入", seeded > 0, f"{seeded} 行")

    app = QApplication.instance() or QApplication([])
    theme_mod.apply_theme(app, "light")
    ctx = UiContext(config=cfg, db=db, repo=repo, stats=stats,
                    exporter=ReportExporter(stats),
                    service=CollectorService(db, cfg),
                    source_label=lambda: "演示数据（合成）")
    win = MainWindow(ctx)
    win.resize(1240, 820)
    win.show()
    pump(app, 10)

    print("[4] 顶部「近 60 天」预设")
    win._on_preset("60")
    pump(app, 6)
    check("当前周期为 60 天", win._range.length == 60, str(win._range.length))
    check("区间结束于今天", win._range.end == dt.date.today(), str(win._range.end))
    win._set_page(2)                      # 趋势页
    pump(app, 8)
    rows = win.trend.table.rowCount()
    check("趋势表逐日 60 行", rows == 60, f"{rows} 行")
    total = win.trend.kpi_total.value.text()
    check("趋势页有总量数据", total not in ("", "—"), total)

    print("[5] 皮肤：切换到深色（运行时重建界面）")
    before_tabs = win.stack.count()
    win._set_page(4)                      # 设置页（切换后要保住当前页）
    pump(app, 6)
    win.settings.theme_seg.select("dark")
    pump(app, 12)
    check("配置已写入 dark", cfg.theme == "dark", cfg.theme)
    check("实际生效 dark", theme_mod.resolved_mode() == "dark", theme_mod.resolved_mode())
    check("深色底已应用", theme_mod.C["bg"] == theme_mod.DARK["bg"], theme_mod.C["bg"])
    check("界面已重建（页数不变）", win.stack.count() == before_tabs, str(win.stack.count()))
    check("重建后仍停在设置页", win.stack.currentIndex() == 4, str(win.stack.currentIndex()))
    check("导航按钮数量正常", len(win._nav_buttons) == before_tabs, str(len(win._nav_buttons)))
    win._set_page(2)                      # 切回趋势页，验证重建后仍能读出 60 行
    pump(app, 8)
    check("重建后趋势表仍有 60 行", win.trend.table.rowCount() == 60,
          f"{win.trend.table.rowCount()} 行")

    print("[6] 皮肤：跟随系统 / 回到浅色")
    win.settings.theme_seg.select("system")
    pump(app, 12)
    check("配置为 system", cfg.theme == "system", cfg.theme)
    expected = theme_mod.system_scheme()
    check("生效值跟系统一致", theme_mod.resolved_mode() == expected,
          f"{theme_mod.resolved_mode()} / 系统 {expected}")
    win.settings.theme_seg.select("light")
    pump(app, 12)
    check("回到浅色", theme_mod.resolved_mode() == "light", theme_mod.resolved_mode())
    check("浅色底已应用", theme_mod.C["bg"] == theme_mod.LIGHT["bg"], theme_mod.C["bg"])

    print("[7] 重建后功能仍可用")
    win._set_page(0)
    pump(app, 6)
    check("总览页 KPI 有值", win.overview.kpi_total.value.text() not in ("", "—"),
          win.overview.kpi_total.value.text())
    win._on_preset("7")
    pump(app, 6)
    check("切近 7 天正常", win._range.length == 7, str(win._range.length))
    check("分段控件选中 7", win.seg.current() == "7", win.seg.current())

    win._quitting = True
    win.close()
    pump(app, 4)
    db.close()

    print()
    print(f"通过 {len(ok)} 项，失败 {len(fail)} 项")
    for name in fail:
        print("  未通过：" + name)
    return 0 if not fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
