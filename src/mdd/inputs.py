"""Point-in-time inputs: each year's borrowings and share count become known 60 days after the
financial year ends (the SEBI deadline for annual results) and are used for at most 18 months after
that; market value of the shares = close × shares, carried across later splits and bonuses with the
adjusted price."""

import numpy as np
import pandas as pd

LAG_DAYS = 60
MAX_CARRY = pd.DateOffset(months=18)


def availability(fy_end: pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(fy_end) + pd.Timedelta(days=LAG_DAYS)


def asof(table: pd.DataFrame, symbol: str, dates) -> pd.DataFrame:
    """The latest row of `symbol` already available on each date (NaN when none, or when it is more
    than 18 months past its availability date)."""
    t = table[table["symbol"] == symbol].copy()
    t["avail"] = t["fy_end"].map(availability).astype("datetime64[ns]")
    t = t.sort_values("avail")
    d = pd.DataFrame({"date": pd.to_datetime(pd.Index(dates)).astype("datetime64[ns]")})
    m = pd.merge_asof(d.sort_values("date"), t, left_on="date", right_on="avail",
                      direction="backward")
    stale = m["date"] > m["avail"] + MAX_CARRY
    m.loc[stale | m["avail"].isna(), ["borrowings_cr", "shares", "fy_end"]] = np.nan
    return m.set_index(d.sort_values("date").index).sort_index()


def market_cap(panel: pd.DataFrame, table: pd.DataFrame, symbol: str) -> pd.Series:
    """Market value of the shares in ₹ crore: close_t × shares as at the row's financial-year end,
    scaled by adj_close_t / close_t ÷ (adj_close_r / close_r) so splits and bonuses after the year
    end don't break the series (r = last trading day on or before the year end)."""
    p = panel[panel["symbol"] == symbol].sort_values("date").set_index("date")
    a = asof(table, symbol, p.index)
    a.index = p.index
    out = pd.Series(np.nan, index=p.index)
    for fy, g in a.dropna(subset=["fy_end"]).groupby("fy_end"):
        r = p.loc[:fy].iloc[-1] if (p.index <= fy).any() else p.iloc[0]
        ratio_r = r["adj_close"] / r["close"]
        rows = g.index
        out[rows] = (p.loc[rows, "adj_close"] / ratio_r * g["shares"] / 1e7).to_numpy()
    return out
