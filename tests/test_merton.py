import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from mdd.merton import (
    dd,
    equity_value,
    equity_vol,
    mc_default_rate,
    naive_dd,
    pd_,
    solve_iterative,
    solve_point,
)

R, T = 0.065, 1.0


@pytest.mark.parametrize("lev", [0.2, 0.5, 0.8])
@pytest.mark.parametrize("sV", [0.15, 0.3])
def test_round_trip(lev, sV):
    V, D = 100.0, 100.0 * lev
    E, sE = equity_value(V, D, sV, R, T), equity_vol(V, D, sV, R, T)
    v, s = solve_point(E, sE, D, R, T)
    assert v == pytest.approx(V, rel=1e-8) and s == pytest.approx(sV, rel=1e-8)


def test_extremes_solve():
    v, s = solve_point(100.0, 0.3, 1e-6, R, T)  # almost no debt
    assert v == pytest.approx(100.0, rel=1e-6) and s == pytest.approx(0.3, rel=1e-6)
    V, D, sV = 100.0, 140.0, 0.25  # debt above assets
    v, s = solve_point(equity_value(V, D, sV, R, T), equity_vol(V, D, sV, R, T), D, R, T)
    assert v == pytest.approx(V, rel=1e-6) and np.isfinite(s)


def test_iterative_recovers_asset_vol():
    rng = np.random.default_rng(0)
    n, sV, D = 3 * 252, 0.25, 60.0
    V = 100 * np.exp(np.cumsum(rng.normal(0, sV / np.sqrt(252), n)))
    E = np.array([equity_value(v, D, sV, R, T) for v in V])
    dates = pd.bdate_range("2017-01-02", periods=n)
    Vh, s = solve_iterative(pd.Series(E, dates), pd.Series(D, dates), R, T)
    assert abs(s / sV - 1) < 0.05  # calendar annualisation adds ~1.7% on business-day steps
    assert np.allclose(Vh.iloc[-50:], V[-50:], rtol=0.02)


def test_monte_carlo_matches_pd():
    V, D, sV, mu = 100.0, 70.0, 0.3, 0.05
    rate, se = mc_default_rate(V, D, sV, mu, T, n=200_000, seed=1)
    assert abs(rate - pd_(dd(V, D, sV, mu, T))) < 3 * se


def test_naive_dd_by_hand():
    E, F, sE, r = 60.0, 40.0, 0.5, 0.1
    sD = 0.05 + 0.25 * sE
    sV = 0.6 * sE + 0.4 * sD
    want = (np.log(100 / 40) + (r - sV**2 / 2)) / sV
    assert naive_dd(E, F, sE, r, T) == pytest.approx(want)
    assert pd_(0.0) == pytest.approx(norm.cdf(0.0))
