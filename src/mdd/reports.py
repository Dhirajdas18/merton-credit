"""`mdd report <topic>`: each topic's numbers and charts. Every README figure is printed here."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mdd import plots

DATA = Path("docs/data")
R, T = 0.065, 1.0  # the series' constant rate; one-year horizon


def dd_from_market(E: float, sE: float, D: float, r: float = R, T: float = T) -> dict:
    """Solve V, σ_V from market cap, equity vol and debt; DD with drift = r."""
    from mdd.merton import dd, pd_, solve_point

    V, sV = solve_point(E, sE, D, r, T)
    d = float(dd(V, D, sV, r, T))
    return {"V": V, "sV": sV, "dd": d, "pd": pd_(d)}


def model_chart(out_dir: Path) -> dict:
    lev = np.geomspace(0.05, 5, 40)  # debt as a multiple of market cap
    fig, ax = plt.subplots(figsize=(10, 4.6))
    out = {}
    for j, sE in enumerate((0.25, 0.40, 0.60)):
        y = [dd_from_market(100.0, sE, 100.0 * x)["dd"] for x in lev]
        ax.plot(lev, y, color=plots.SERIES[j], lw=2)
        plots.label_line_end(ax, lev[-1], y[-1], f"share volatility {sE:.0%}", plots.SERIES[j])
        out[sE] = y
    ax.set_xscale("log")
    ax.set_xticks([0.05, 0.1, 0.3, 1, 3], ["0.05", "0.1", "0.3", "1", "3"])
    ax.minorticks_off()
    ax.set_xlabel("Debt as a multiple of the shares’ market value (log scale)")
    ax.set_ylabel("Distance to default (standard deviations)")
    ax.set_title("More debt and jumpier shares: closer to default", loc="left")
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(right=0.8)
    plots.save(fig, out_dir, "model")
    return {"lev": lev.tolist(), "dd": {str(k): v for k, v in out.items()}}


def report_model(out_dir: Path) -> dict:
    """The Merton model on made-up companies with known answers: round trip, the iterative daily
    solver, Monte Carlo, and DD against the naive DD."""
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

    errs = []
    for lev in (0.2, 0.5, 0.8):
        for sV in (0.15, 0.3):
            V, D = 100.0, 100.0 * lev
            v, s = solve_point(equity_value(V, D, sV, R, T), equity_vol(V, D, sV, R, T), D, R, T)
            errs.append(max(abs(v / V - 1), abs(s / sV - 1)))
    it = []
    for seed in range(5):
        rng = np.random.default_rng(seed)
        n, sV, D = 3 * 252, 0.25, 60.0
        V = 100 * np.exp(np.cumsum(rng.normal(0, sV / np.sqrt(252), n)))
        dates = pd.bdate_range("2017-01-02", periods=n)
        E = pd.Series([equity_value(v, D, sV, R, T) for v in V], dates)
        _, s = solve_iterative(E, pd.Series(D, dates), R, T)
        # same yardstick as the solver: business days are 1.4 calendar days apart on average
        realised = float(np.std(np.diff(np.log(V)), ddof=1) * np.sqrt(365 / 1.4))
        it.append(abs(s / realised - 1))
    zs = []
    for V, D, sV in ((100.0, 50.0, 0.3), (100.0, 80.0, 0.2), (100.0, 90.0, 0.4)):
        p, se = mc_default_rate(V, D, sV, R, T, n=200_000, seed=2)
        zs.append(abs(p - pd_(dd(V, D, sV, R, T))) / se)
    ex = dd_from_market(100.0, 0.40, 100.0)
    nv = float(naive_dd(100.0, 100.0, 0.40, R, T))
    chart = model_chart(out_dir)
    res = {"round_trip_max_err": max(errs), "iterative_max_err": max(it), "mc_max_z": max(zs),
           "example": ex, "example_naive": nv, "chart": chart}
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "model.json").write_text(json.dumps(res, indent=1))
    return {
        "round trip on 6 made-up companies, largest relative error in V or σ_V": f"{max(errs):.1e}",
        "iterative daily solver, 5 simulated 3-year paths: largest σ_V error vs the path's own vol":
            f"{max(it):.2%}",
        "Monte Carlo default share vs N(−DD), 3 companies × 200,000 paths: largest gap":
            f"{max(zs):.1f} standard errors",
        "example (market cap 100, debt 100, share vol 40%): V, σ_V, DD, PD; naive DD":
            f"{ex['V']:.1f}, {ex['sV']:.1%}, {ex['dd']:.2f}, {ex['pd']:.2%}; {nv:.2f}",
    }


REPORTS = {"model": report_model}
