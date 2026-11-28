import pandas as pd

from mdd.data import LAST_DAY, panel


def test_panel_never_past_last_day(tmp_path):
    days = pd.bdate_range("2025-11-20", "2025-12-05")
    pd.DataFrame({"date": days, "symbol": "X", "close": 1.0}).to_parquet(tmp_path / "panel.parquet")
    p = panel(["date", "close"], end="2026-06-30", lake_dir=tmp_path)
    assert p["date"].max() <= pd.Timestamp(LAST_DAY) and len(p) == 5
