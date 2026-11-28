"""The NSE lake (MDD_LAKE_DIR: panel.parquet, market.parquet), read with a date filter so nothing
after LAST_DAY is ever loaded: the last year before the latest data stays a sealed holdout."""

import os
from pathlib import Path

import pandas as pd

LAST_DAY = "2025-11-26"


def _dir() -> Path:
    d = os.environ.get("MDD_LAKE_DIR")
    if not d:
        raise FileNotFoundError("set MDD_LAKE_DIR")
    return Path(d)


def panel(columns: list[str], end: str = LAST_DAY, lake_dir=None) -> pd.DataFrame:
    """Stock rows up to min(end, LAST_DAY)."""
    d = Path(lake_dir) if lake_dir else _dir()
    last = min(pd.Timestamp(end), pd.Timestamp(LAST_DAY))
    return pd.read_parquet(d / "panel.parquet", columns=columns, filters=[("date", "<=", last)])
