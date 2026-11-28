import numpy as np
import pandas as pd

from mdd.inputs import asof, availability, market_cap


def _table():
    return pd.DataFrame({"symbol": "X", "fy_end": pd.to_datetime(["2016-03-31", "2017-03-31"]),
                         "borrowings_cr": [100.0, 200.0], "shares": [1e7, 1e7]})


def test_row_not_used_before_availability():
    dates = pd.to_datetime(["2016-05-29", "2016-05-30", "2017-05-30", "2018-12-01"])
    a = asof(_table(), "X", dates)
    assert np.isnan(a["borrowings_cr"].iloc[0])  # 31 Mar + 60 days = 30 May
    assert a["borrowings_cr"].iloc[1] == 100.0 and a["borrowings_cr"].iloc[2] == 200.0
    assert np.isnan(a["borrowings_cr"].iloc[3])  # more than 18 months after 30 May 2017
    assert availability(pd.Timestamp("2016-03-31")) == pd.Timestamp("2016-05-30")


def test_market_cap_continuous_across_split():
    days = pd.bdate_range("2016-04-01", "2016-08-31")
    close = np.where(days < "2016-07-01", 100.0, 50.0)  # 1:2 split on 1 Jul
    factor = np.where(days < "2016-07-01", 0.5, 1.0)  # adj_close = close × factor
    p = pd.DataFrame({"date": days, "symbol": "X", "close": close, "adj_close": close * factor})
    tab = _table().iloc[:1].assign(fy_end=pd.Timestamp("2016-03-31"))
    p0 = pd.DataFrame({"date": [pd.Timestamp("2016-03-31")], "symbol": "X", "close": [100.0],
                       "adj_close": [50.0]})
    mc = market_cap(pd.concat([p0, p], ignore_index=True), tab, "X")
    jump = mc.loc["2016-07-01"] / mc.loc["2016-06-30"]
    assert abs(jump - 1) < 1e-12 and abs(mc.loc["2016-06-01"] - 100.0 * 1e7 / 1e7) < 1e-9
