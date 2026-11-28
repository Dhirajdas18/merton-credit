import numpy as np
import pandas as pd

from mdd.sample import FINANCIALS, draw_controls, events


def _panel():
    days = pd.bdate_range("2015-01-01", periods=600)
    rows = []
    crash = np.r_[np.full(100, 100.0), np.linspace(100, 10, 200), np.full(300, 10)]
    for s, path in (("CRASH", crash),
                    ("FLAT", np.full(600, 50.0)), ("YESBANK", np.r_[np.full(300, 100.0),
                                                                    np.full(300, 5.0)])):
        rows.append(pd.DataFrame({"date": days, "symbol": s, "adj_close": path, "in_uni": True}))
    return pd.concat(rows, ignore_index=True)


def test_events_rule():
    e = events(_panel())
    assert set(e["symbol"]) == {"CRASH", "YESBANK"}
    assert e.set_index("symbol").at["CRASH", "worst"] <= -0.75


def test_controls_exclude_events_and_financials():
    p = _panel()
    extra = [pd.DataFrame({"date": p["date"].unique(), "symbol": f"S{i}", "adj_close": 10.0,
                           "in_uni": True}) for i in range(10)]
    p = pd.concat([p, *extra], ignore_index=True)
    e = events(p)
    c1 = draw_controls(p, e, 4, seed=1)
    c2 = draw_controls(p, e, 4, seed=1)
    assert list(c1) == list(c2) and len(c1) == 4
    assert not set(c1) & (set(e["symbol"]) | FINANCIALS)
