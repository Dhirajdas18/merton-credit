import numpy as np
import pandas as pd
import pytest

from mdd.logit import auc, cluster_bootstrap, fit_logit, loco_predict, predict
from mdd.panel import label_ahead, price_signals


def test_label_uses_next_252_own_rows_and_handles_delisting():
    days = pd.bdate_range("2016-01-01", periods=400)
    c = pd.Series(np.r_[np.full(100, 100.0), np.linspace(100, 20, 50)], days[:150])  # stops trading
    y, ok = label_ahead(c, last_day=days[-1])
    assert y.iloc[0] == 1 and ok.iloc[0]  # fell 80% before trading stopped: scored
    c2 = pd.Series(np.full(400, 50.0), days)
    y2, ok2 = label_ahead(c2, last_day=days[-1])
    assert y2.iloc[0] == 0 and ok2.iloc[100]
    assert not ok2.iloc[-10]  # window runs past the data end: unscored


def test_price_signals_past_only():
    days = pd.bdate_range("2016-01-01", periods=300)
    c = pd.Series(np.linspace(100, 130, 300), days)
    c2 = c.copy()
    c2.iloc[-1] = 1000.0  # today's spike changes nothing but today's drawdown
    a, b = price_signals(c), price_signals(c2)
    assert a["mom"].iloc[-1] == pytest.approx(c.iloc[-22] / c.iloc[-253] - 1)
    assert a["mom"].iloc[-1] == b["mom"].iloc[-1]
    assert a["dd"].iloc[-1] == pytest.approx(0.0)


def test_logit_recovers_signal_and_loco_excludes_own_company():
    rng = np.random.default_rng(0)
    n = 4000
    x = rng.normal(size=(n, 1))
    p = 1 / (1 + np.exp(-(-1 + 2 * x[:, 0])))
    y = (rng.random(n) < p).astype(float)
    b = fit_logit(x, y)
    assert abs(b[1] / np.std(x) - 2) < 0.3
    df = pd.DataFrame({"g": np.repeat(np.arange(20), n // 20), "x": x[:, 0], "y": y})
    df.loc[df.g == 0, "y"] = 1.0  # one company that is all events
    pr = loco_predict(df, "y", ["x"], "g")
    assert pr[df.g == 0].mean() < 0.9  # its own rows didn't train its model


def test_bootstrap_and_auc():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"g": np.repeat(np.arange(50), 20), "diff": rng.normal(-0.05, 0.1, 1000)})
    m, p = cluster_bootstrap(d, "diff", "g", n=2000, seed=0)
    assert m < 0 and p < 0.05
    assert auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert predict(np.array([0.0, 1.0]), np.zeros((1, 1)))[0] == 0.5


def test_report_test_runs_once(tmp_path, monkeypatch):
    import mdd.reports as r

    monkeypatch.setattr(r, "RUNS", tmp_path)
    (tmp_path / "test.json").write_text("{}")
    with pytest.raises(SystemExit):
        r.report_test(tmp_path)
