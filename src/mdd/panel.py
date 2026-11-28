"""The test's monthly rows: at each month-end a company is in the universe, its price signals,
distance to default (Merton and naive) and the label (a fall of 75% or more within its next 252
trading days), exactly as runs/preregistration.md specifies."""

import numpy as np
import pandas as pd

from mdd.inputs import asof, market_cap
from mdd.merton import dd as merton_dd
from mdd.merton import naive_dd, solve_point

WINDOW, FALL = 252, 0.75
R, T = 0.065, 1.0
MIN_RETURNS = 200
D_FLOOR = 0.01  # D at least 1% of E, so the model is defined for debt-free companies
DD_CAP = (-5.0, 10.0)
STOPPED = pd.Timedelta(days=30)  # data ending this long before the last day = stopped trading


def label_ahead(close: pd.Series, last_day) -> tuple[pd.Series, pd.Series]:
    """y = 1 if the lowest close over the next 252 of the stock's own trading days is ≤ 25% of
    today's (the sample's event rule). Scored when 252 days follow, or when trading stopped before
    the data's last day (a suspended or delisted stock is judged on the closes it had)."""
    c = close.dropna()
    ahead = c[::-1].shift(1).rolling(WINDOW, min_periods=1).min()[::-1]  # next 1..252 rows
    y = (ahead / c <= 1 - FALL).astype(float)
    n_after = pd.Series(np.arange(len(c))[::-1], c.index)
    stopped = c.index[-1] < pd.Timestamp(last_day) - STOPPED
    ok = (n_after >= WINDOW) | (stopped & (n_after >= 1))
    return y, ok


def price_signals(close: pd.Series) -> pd.DataFrame:
    """Past-only signals: 252-day volatility (calendar-annualised), drawdown from the 252-day high,
    12-1 momentum, and the past 252-day log return (the naive DD's drift)."""
    c = close.dropna()
    r = np.log(c).diff()
    gap = pd.Series(c.index, c.index).diff().dt.days
    n = r.rolling(WINDOW, min_periods=MIN_RETURNS).count()
    vol = r.rolling(WINDOW, min_periods=MIN_RETURNS).std() * np.sqrt(
        365 / gap.rolling(WINDOW, min_periods=MIN_RETURNS).mean())
    return pd.DataFrame({"vol": vol, "n_ret": n,
                         "dd": c / c.rolling(WINDOW, min_periods=1).max() - 1,
                         "mom": c.shift(21) / c.shift(WINDOW) - 1,
                         "rpast": np.log(c / c.shift(WINDOW))})


def build(panel: pd.DataFrame, fund: pd.DataFrame, symbols: list[str], last_day) -> pd.DataFrame:
    """One row per (company, month-end in the universe) with inputs, both DDs, signals and label."""
    rows = []
    month_end = panel.groupby(panel["date"].dt.to_period("M"))["date"].transform("max")
    for s in symbols:
        p = panel[panel["symbol"] == s].sort_values("date")
        if p.empty:
            continue
        c = p.set_index("date")["adj_close"]
        sig = price_signals(c)
        y, ok = label_ahead(c, last_day)
        E = market_cap(p, fund, s)
        keep = p[(p["date"] == month_end.loc[p.index]) & p["in_uni"].astype(bool)]["date"]
        a = asof(fund, s, keep)
        a.index = keep.to_numpy()
        for d in keep:
            rows.append({"symbol": s, "date": d, "E": E.get(d, np.nan),
                         "D_raw": a.at[d, "borrowings_cr"], **sig.loc[d].to_dict(),
                         "y": y.get(d, np.nan), "scored": bool(ok.get(d, False))})
    out = pd.DataFrame(rows)
    out["D"] = np.maximum(out["D_raw"], D_FLOOR * out["E"])
    out["floored"] = out["D_raw"] < D_FLOOR * out["E"]
    out["dd_merton"], out["solve_failed"] = np.nan, False
    for i, r in out.iterrows():
        if not (np.isfinite(r["E"]) and np.isfinite(r["D"]) and np.isfinite(r["vol"])):
            continue
        try:
            V, sV = solve_point(r["E"], r["vol"], r["D"], R, T)
            out.at[i, "dd_merton"] = float(np.clip(merton_dd(V, r["D"], sV, R, T), *DD_CAP))
        except (ValueError, FloatingPointError):
            out.at[i, "solve_failed"] = True
    out["dd_naive"] = np.clip(naive_dd(out["E"], out["D"], out["vol"], out["rpast"], T), *DD_CAP)
    out["log_e"] = np.log(out["E"])
    return out
