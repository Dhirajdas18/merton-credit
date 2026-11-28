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


FUNDAMENTALS = Path("data/fundamentals.csv")  # local, never committed
# Market values the companies printed in their own annual reports (report file, line), for the
# input check: our close x shares must match them.
PRINTED_MCAP = [
    ("ABREL", "2024-03-31", 18207.0, "FY2024"), ("ATGL", "2019-03-31", 14115.0, "FY2019"),
    ("DWARKESH", "2020-03-31", 312.0, "FY2020"), ("JINDALSTEL", "2016-03-31", 5512.29, "FY2016"),
    ("JPASSOCIAT", "2016-03-31", 1872.99, "FY2016"), ("MPHASIS", "2020-03-31", 12400.0, "FY2020"),
    ("MPHASIS", "2019-03-31", 18500.0, "FY2020"), ("HEGAM", "2016-03-31", 559.0, "FY2016"),
]


def sample_frame():
    """The rule-based sample from the lake (prices only) and the local debt table."""
    from mdd.data import panel
    from mdd.sample import FINANCIALS, draw_controls, events

    p = panel(["date", "symbol", "close", "adj_close", "in_uni"])
    p = p[p["symbol"].isin(set(p.loc[p["in_uni"].astype(bool), "symbol"]))]
    ev = events(p)
    ne = ev[~ev["symbol"].isin(FINANCIALS)]
    controls = draw_controls(p, ev, len(ne))
    fund = pd.read_csv(FUNDAMENTALS, parse_dates=["fy_end"])
    return p, ev, ne, controls, fund


def report_sample(out_dir: Path) -> dict:
    """The sample, the debt table's coverage and the input checks. No distance to default is
    computed here (it is pre-registered first)."""
    from mdd.inputs import asof

    p, ev, ne, controls, fund = sample_frame()
    syms = list(ne["symbol"]) + controls
    inu = p[p["in_uni"].astype(bool) & p["symbol"].isin(syms)]
    me = inu[inu["date"] == inu.groupby(inu["date"].dt.to_period("M"))["date"].transform("max")]
    months = covered = 0
    for s, g in me.groupby("symbol"):
        a = asof(fund, s, g["date"].sort_values())
        months += len(g)
        covered += int(a["borrowings_cr"].notna().sum())
    gaps = []
    for s, sym, v, _ in PRINTED_MCAP:
        g = p[p["symbol"] == s].set_index("date").sort_index().loc[:sym]
        r = fund[(fund["symbol"] == s) & (fund["fy_end"] == pd.Timestamp(sym))]
        gaps.append(float(g["close"].iloc[-1] * r["shares"].iloc[0] / 1e7 / v - 1))
    covid = ne[(ne["first_day"] >= "2019-03-01") & (ne["first_day"] <= "2020-03-31")]
    adani = ne[ne["symbol"].isin(["ADANIENSOL", "ADANIGREEN", "ATGL"])]
    res = {"events_all": len(ev), "events_nonfin": len(ne), "controls": len(controls),
           "universe": int(p["symbol"].nunique()), "company_dates": len(fund),
           "reports": len(fund.groupby(["symbol", "report"])),
           "months": months, "covered": covered, "mcap_max_gap": max(abs(x) for x in gaps),
           "covid": len(covid), "adani": len(adani), "basis_consolidated":
           float((fund["basis"].str.lower().str.startswith("consol")).mean())}
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "sample.json").write_text(json.dumps(res, indent=1))
    return {
        "universe stocks, events (≥75% fall within 252 days while in the universe), non-financial":
            f"{res['universe']}, {res['events_all']}, {res['events_nonfin']}",
        "controls (seeded draw, matched on first year in the universe)": f"{res['controls']}",
        "event firms tagged: falls running into March 2020; Adani 2022":
            f"{res['covid']}; {res['adani']}",
        "annual reports the debt table draws on; company balance-sheet dates; share consolidated":
            f"{res['reports']}; {res['company_dates']}; {res['basis_consolidated']:.0%}",
        "in-universe month-ends with point-in-time debt and shares": (
            f"{covered:,} of {months:,} ({covered / months:.1%})"),
        "market value vs figures printed in 8 annual reports: largest gap":
            f"{res['mcap_max_gap']:.1%}",
    } | sample_chart(out_dir, ne, me, fund)


def sample_chart(out_dir: Path, ne: pd.DataFrame, me: pd.DataFrame, fund: pd.DataFrame) -> dict:
    """When the collapses started, and how much of each year's sample has debt data."""
    from mdd.inputs import asof

    years = range(2014, 2026)
    starts = ne["first_day"].dt.year.value_counts().reindex(years, fill_value=0)
    cov = {}
    for y in years:
        g = me[me["date"].dt.year == y]
        n = ok = 0
        for s, h in g.groupby("symbol"):
            a = asof(fund, s, h["date"].sort_values())
            n, ok = n + len(h), ok + int(a["borrowings_cr"].notna().sum())
        cov[y] = ok / n if n else float("nan")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2))
    a.bar(list(years), starts.values, color=plots.SERIES[1], width=0.7)
    a.set_title("Collapses by the year the fall began", loc="left")
    a.set_ylabel("Non-financial companies")
    b.bar(list(years), [100 * cov[y] for y in years], color=plots.SERIES[0], width=0.7)
    b.set_ylim(0, 100)
    b.set_title("Sample months with debt and share data", loc="left")
    b.set_ylabel("Share of company-months (%)")
    for ax in (a, b):
        ax.grid(axis="x", visible=False)
    fig.subplots_adjust(wspace=0.25)
    plots.save(fig, out_dir, "sample")
    return {"collapses starting 2017-2019": f"{int(starts.loc[2017:2019].sum())} of {len(ne)}",
            "lowest yearly coverage": f"{min(cov.values()):.1%}"}


RUNS = Path("runs")
PANEL = Path("data/derived/dd_panel.parquet")  # local: the test's rows, reused by later topics
BASE = ["vol", "dd", "mom", "log_e"]


def _test_once(df: pd.DataFrame, dd_col: str, weight: str | None = None) -> dict:
    from mdd.logit import cluster_bootstrap, loco_predict, log_loss

    d = df.dropna(subset=BASE + [dd_col]).copy()
    d["p_base"] = loco_predict(d, "y", BASE, "symbol", weight)
    d["p_dd"] = loco_predict(d, "y", BASE + [dd_col], "symbol", weight)
    d["diff"] = log_loss(d["y"], d["p_dd"]) - log_loss(d["y"], d["p_base"])
    mean, p = cluster_bootstrap(d, "diff", "symbol", n=10_000, seed=20261128, w=weight)
    w = np.ones(len(d)) if weight is None else d[weight].to_numpy()
    base = float(np.average(log_loss(d["y"], d["p_base"]), weights=w))
    return {"rows": len(d), "companies": int(d["symbol"].nunique()), "events": int(d["y"].sum()),
            "loss_base": base, "loss_dd": base + mean, "mean_diff": mean, "p": p,
            "pass": bool(mean < 0 and p < 0.05)}


def report_test(out_dir: Path) -> dict:
    """The pre-registered test, run once: does distance to default lower out-of-sample log loss
    beyond price signals? Writes runs/test.json and refuses to run again."""
    from mdd.data import LAST_DAY
    from mdd.logit import auc
    from mdd.panel import build

    path = RUNS / "test.json"
    if path.exists():
        raise SystemExit(f"{path} exists: the test runs once only")
    p, ev, ne, controls, fund = sample_frame()
    syms = list(ne["symbol"]) + controls
    df = build(p, fund, syms, LAST_DAY)
    PANEL.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PANEL)
    sc = df[df["scored"]].copy()
    tags = set(ne.loc[(ne["first_day"] >= "2019-03-01") & (ne["first_day"] <= "2020-03-31"),
                      "symbol"]) | {"ADANIENSOL", "ADANIGREEN", "ATGL"}
    from mdd.sample import FINANCIALS, first_year

    fy = first_year(p)
    n_pool = int((~fy.index.isin(set(ev["symbol"]) | FINANCIALS)).sum())
    sc["w"] = np.where(sc["symbol"].isin(controls), n_pool / len(controls), 1.0)
    res = {"rows_built": len(df), "scored": int(sc["dd_merton"].notna().sum()),
           "floored": int(df["floored"].sum()), "solve_failed": int(df["solve_failed"].sum()),
           "main": _test_once(sc, "dd_merton"),
           "naive": _test_once(sc, "dd_naive"),
           "excl_tags": _test_once(sc[~sc["symbol"].isin(tags)], "dd_merton"),
           "weighted": _test_once(sc, "dd_merton", "w"), "pool": n_pool}
    a = sc.dropna(subset=BASE + ["dd_merton"])
    res["auc"] = {"dd_merton": auc(a["y"], -a["dd_merton"]),
                  "dd_naive": auc(a["y"], -a["dd_naive"]),
                  "vol": auc(a["y"], a["vol"]), "dd": auc(a["y"], -a["dd"]),
                  "mom": auc(a["y"], -a["mom"]), "log_e": auc(a["y"], -a["log_e"])}
    RUNS.mkdir(exist_ok=True)
    path.write_text(json.dumps(res, indent=1))
    m = res["main"]
    out = {"company-months built; scored with every input":
               f"{res['rows_built']:,}; {res['scored']:,}",
           "debt floored at 1% of market value; solver failures":
               f"{res['floored']:,}; {res['solve_failed']}",
           "main test rows, companies, event months":
               f"{m['rows']:,}, {m['companies']}, {m['events']}",
           "log loss, price signals → + Merton DD": (
               f"{m['loss_base']:.4f} → {m['loss_dd']:.4f} ({m['mean_diff']:+.4f}), "
               f"p {m['p']:.3f}"),
           "PASS (pre-registered rule)": "yes" if m["pass"] else "no"}
    for k, name in (("naive", "naive DD"), ("excl_tags", "excluding covid/Adani firms"),
                    ("weighted", "weighted to the universe")):
        r = res[k]
        out[f"  beside - {name}: change, p"] = f"{r['mean_diff']:+.4f}, {r['p']:.3f}"
    out["AUC alone: Merton DD / naive DD / volatility / drawdown / momentum / size"] = " / ".join(
        f"{res['auc'][k]:.3f}" for k in ("dd_merton", "dd_naive", "vol", "dd", "mom", "log_e"))
    return out


def report_testview(out_dir: Path) -> dict:
    """Chart and lab data of the test, read from runs/test.json (never reruns it)."""
    t = json.loads((RUNS / "test.json").read_text())
    names = {"vol": "Share volatility", "dd_merton": "Merton distance to default",
             "dd_naive": "Naive distance to default", "dd": "Drawdown from the 1-year high",
             "log_e": "Smaller market value", "mom": "Weak 12-1 momentum"}
    order = sorted(names, key=lambda k: t["auc"][k])
    fig, ax = plt.subplots(figsize=(10, 4.4))
    colors = [plots.SERIES[1] if k.startswith("dd_") else plots.SERIES[0] for k in order]
    ax.barh([names[k] for k in order], [t["auc"][k] for k in order], color=colors, height=0.6)
    ax.axvline(0.5, color=plots.MUTED, lw=1)
    ax.set_xlim(0.45, 0.75)
    ax.set_xlabel("Chance a collapse month ranks riskier than a normal month (AUC)")
    ax.set_title("How well each signal alone ranks collapse months", loc="left")
    ax.grid(axis="y", visible=False)
    for i, k in enumerate(order):
        ax.text(t["auc"][k] + 0.003, i, f"{t['auc'][k]:.3f}", va="center", fontsize=10)
    fig.subplots_adjust(left=0.3)
    plots.save(fig, out_dir, "test")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "test.json").write_text(json.dumps(t, indent=1))
    return {k: f"{v:.3f}" for k, v in t["auc"].items()}


ALARM = 1.5  # pre-registered distance-to-default alarm level
LOOKBACK = 12  # months before a fall begins in which an alarm counts as a warning


def alarm_stats(pan: pd.DataFrame, starts: pd.Series, controls: list[str], col: str, thr: float,
                low_is_risky: bool = True) -> dict:
    """Warnings (an alarm within the 12 months before each fall began), median lead in months, and
    the share of control company-months in alarm."""
    on = pan[col] < thr if low_is_risky else pan[col] > thr
    hit, leads, evaluable = 0, [], 0
    for s, start in starts.items():
        g = pan[(pan["symbol"] == s) & (pan["date"] < start)
                & (pan["date"] >= start - pd.DateOffset(months=LOOKBACK))]
        if len(g) < 6:  # fewer than 6 month-ends of inputs before the fall: cannot be judged
            continue
        evaluable += 1
        a = g[on.loc[g.index]]
        if len(a):
            hit += 1
            leads.append((start - a["date"].min()).days / 30.44)
    ctl = pan["symbol"].isin(controls)
    return {"warned": hit, "events": evaluable,
            "median_lead": float(np.median(leads)) if leads else float("nan"),
            "false_alarm": float(on[ctl].mean())}


def report_lead(out_dir: Path) -> dict:
    """Lead time and false alarms of distance to default against volatility and drawdown alarms
    set to the same false-alarm rate (from the saved test panel; nothing refitted)."""
    pan = pd.read_parquet(PANEL)
    p, ev, ne, controls, fund = sample_frame()
    starts = ne.set_index("symbol")["first_day"]
    pan = pan.dropna(subset=["dd_merton", "vol", "dd"]).reset_index(drop=True)
    res = {"dd": alarm_stats(pan, starts, controls, "dd_merton", ALARM)}
    fa = res["dd"]["false_alarm"]
    ctl = pan[pan["symbol"].isin(controls)]
    v_thr = float(ctl["vol"].quantile(1 - fa))
    d_thr = float(ctl["dd"].quantile(fa))
    res["vol"] = (alarm_stats(pan, starts, controls, "vol", v_thr, low_is_risky=False)
                  | {"thr": v_thr})
    res["drawdown"] = alarm_stats(pan, starts, controls, "dd", d_thr) | {"thr": d_thr}
    # median paths around the fall, months -24..+12
    rel = []
    for s, start in starts.items():
        g = pan[pan["symbol"] == s]
        m = ((g["date"].dt.year - start.year) * 12 + g["date"].dt.month - start.month)
        rel.append(pd.DataFrame({"m": m, "dd": g["dd_merton"].to_numpy()}))
    rel = pd.concat(rel)
    path = rel[(rel.m >= -24) & (rel.m <= 12)].groupby("m")["dd"].agg(["median", "count"])
    ctl_med = float(ctl["dd_merton"].median())
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.plot(path.index, path["median"], color=plots.SERIES[1], lw=2)
    plots.label_line_end(ax, path.index[-1], path["median"].iloc[-1], "collapse firms (median)",
                         plots.SERIES[1])
    ax.axhline(ctl_med, color=plots.SERIES[0], lw=2)
    ax.text(-24, ctl_med + 0.15, "control firms (median, all months)", color=plots.SERIES[0])
    ax.axhline(ALARM, color=plots.MUTED, lw=1, ls="--")
    ax.text(-24, ALARM + 0.1, "alarm level 1.5", color=plots.TEXT_2, fontsize=10)
    ax.axvline(0, color=plots.MUTED, lw=1)
    ax.set_xlabel("Months from the start of the fall")
    ax.set_ylabel("Distance to default")
    ax.set_title("Collapse firms sit lower all along; distance drops after the fall starts",
                 loc="left")
    ax.grid(axis="x", visible=False)
    fig.subplots_adjust(right=0.8)
    plots.save(fig, out_dir, "lead")
    # Added after seeing that 1.5 never fires (not pre-registered): each signal's alarm set where
    # 10% of control company-months are in alarm
    q = {"dd_merton": float(ctl["dd_merton"].quantile(0.1))}
    res["at10"] = {
        "dd": alarm_stats(pan, starts, controls, "dd_merton", q["dd_merton"]),
        "vol": alarm_stats(pan, starts, controls, "vol", float(ctl["vol"].quantile(0.9)), False),
        "drawdown": alarm_stats(pan, starts, controls, "dd", float(ctl["dd"].quantile(0.1)))}
    res["path"] = {int(k): float(v) for k, v in path["median"].items()}
    res["control_median"] = ctl_med
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "lead.json").write_text(json.dumps(res, indent=1))
    out = {}
    for k, name in (("dd", f"distance to default below {ALARM}"),
                    ("vol", f"volatility above {res['vol']['thr']:.0%}"),
                    ("drawdown", f"drawdown beyond {res['drawdown']['thr']:.0%}")):
        r = res[k]
        out[f"{name}: warned (12 months before), median lead (months), control months in alarm"] = (
            f"{r['warned']} of {r['events']}, {r['median_lead']:.1f}, {r['false_alarm']:.1%}")
    for k, name in (("dd", "distance to default"), ("vol", "volatility"), ("drawdown", "drawdown")):
        r = res["at10"][k]
        out[f"[added] alarm at 10% control false alarms - {name}: warned, median lead"] = (
            f"{r['warned']} of {r['events']}, {r['median_lead']:.1f}")
    out["median distance to default: 12 / 6 / 0 months before the fall; controls"] = (
        f"{res['path'].get(-12, float('nan')):.2f} / {res['path'].get(-6, float('nan')):.2f} / "
        f"{res['path'].get(0, float('nan')):.2f}; {ctl_med:.2f}")
    return out


def _auc_diff(d: pd.DataFrame, a: str, b: str, n: int = 2000, seed: int = 20261128) -> tuple:
    """AUC(a) − AUC(b) (scores oriented: higher = riskier) and a company-bootstrap 95% range."""
    from mdd.logit import auc

    base = auc(d["y"], d[a]) - auc(d["y"], d[b])
    rng = np.random.default_rng(seed)
    syms = d["symbol"].unique()
    groups = {s: g for s, g in d.groupby("symbol")}
    draws = []
    for _ in range(n):
        g = pd.concat([groups[s] for s in rng.choice(syms, len(syms))])
        if g["y"].nunique() == 2:
            draws.append(auc(g["y"], g[a]) - auc(g["y"], g[b]))
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return float(base), float(lo), float(hi)


def report_variants(out_dir: Path) -> dict:
    """Merton against naive distance to default, and distance to default against volatility
    within the tagged groups (from the saved test panel)."""
    from scipy.stats import spearmanr

    from mdd.logit import auc
    from mdd.sample import FINANCIALS

    pan = pd.read_parquet(PANEL)
    p, ev, ne, controls, fund = sample_frame()
    d = pan[pan["scored"]].dropna(subset=["dd_merton", "dd_naive", "vol"]).copy()
    d["r_merton"], d["r_naive"], d["r_vol"] = -d["dd_merton"], -d["dd_naive"], d["vol"]
    rho = float(spearmanr(d["dd_merton"], d["dd_naive"]).statistic)
    mn = _auc_diff(d, "r_merton", "r_naive")
    mv = _auc_diff(d, "r_merton", "r_vol")
    win = (ne["first_day"] >= "2019-03-01") & (ne["first_day"] <= "2020-03-31")
    covid = set(ne.loc[win, "symbol"])
    adani = {"ADANIENSOL", "ADANIGREEN", "ATGL"}
    other = set(ne["symbol"]) - covid - adani
    groups = {}
    sets = (("other collapses", other), ("COVID-window", covid), ("Adani 2022", adani))
    for name, ev_set in sets:
        g = d[d["symbol"].isin(ev_set | set(controls))]
        groups[name] = {"events": int(g["y"].sum()), "dd": auc(g["y"], g["r_merton"]),
                        "vol": auc(g["y"], g["r_vol"])}
    lenders = sorted(set(ev["symbol"]) & FINANCIALS)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(groups))
    ax.bar(x - 0.18, [v["dd"] for v in groups.values()], 0.34, color=plots.SERIES[1],
           label="distance to default")
    ax.bar(x + 0.18, [v["vol"] for v in groups.values()], 0.34, color=plots.SERIES[0],
           label="share volatility")
    ax.axhline(0.5, color=plots.MUTED, lw=1)
    ax.set_xticks(x, [f"{k}\n({v['events']} collapse months)" for k, v in groups.items()])
    ax.set_ylim(0.3, 1.0)
    ax.set_ylabel("AUC against the control companies")
    ax.set_title("By kind of collapse: neither signal wins everywhere", loc="left")
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="x", visible=False)
    plots.save(fig, out_dir, "variants")
    res = {"spearman": rho, "merton_minus_naive": mn, "merton_minus_vol": mv, "groups": groups,
           "lenders": lenders}
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "variants.json").write_text(json.dumps(res, indent=1))
    out = {"rank correlation, Merton vs naive distance": f"{rho:.3f}",
           "AUC Merton − naive (95% company bootstrap)":
               f"{mn[0]:+.3f} ({mn[1]:+.3f} to {mn[2]:+.3f})",
           "AUC Merton − volatility (95% company bootstrap)":
               f"{mv[0]:+.3f} ({mv[1]:+.3f} to {mv[2]:+.3f})"}
    for k, v in groups.items():
        out[f"{k}: collapse months; AUC distance / volatility"] = (
            f"{v['events']}; {v['dd']:.3f} / {v['vol']:.3f}")
    out["lenders among the 48 collapses (left out)"] = f"{len(lenders)}: {' '.join(lenders)}"
    return out


TOP_N = 20


def book_returns(pan: pd.DataFrame, px: pd.DataFrame, exclude=None) -> pd.Series:
    """Monthly returns of an equal-weight book of the TOP_N names by 12-1 momentum at each month-end
    (among the panel's names that month), held to the next month-end. A name that stops trading
    earns its return to its last close. `exclude(row) -> bool` drops names before ranking."""
    months = sorted(pan["date"].unique())
    out = {}
    for t0, t1 in zip(months[:-1], months[1:], strict=True):
        g = pan[(pan["date"] == t0)].dropna(subset=["mom"])
        if exclude is not None:
            g = g[~g.apply(exclude, axis=1)]
        names = g.nlargest(TOP_N, "mom")["symbol"]
        rets = []
        for s in names:
            c = px[s].dropna()
            a, b = c.loc[:t0], c.loc[:t1]
            if len(a) and len(b):
                rets.append(b.iloc[-1] / a.iloc[-1] - 1)
        if rets:
            out[pd.Timestamp(t1)] = float(np.mean(rets))
    return pd.Series(out)


def book_stats(r: pd.Series) -> dict:
    growth = (1 + r).cumprod()
    years = (r.index[-1] - r.index[0]).days / 365.25 + 1 / 12
    return {"cagr": float(growth.iloc[-1] ** (1 / years) - 1),
            "vol": float(r.std() * np.sqrt(12)), "worst_month": float(r.min()),
            "max_dd": float((growth / growth.cummax() - 1).min())}


def report_filter(out_dir: Path) -> dict:
    """The pre-registered crash filter on a momentum book of the sample companies (descriptive:
    half of them were chosen because they collapsed)."""
    pan = pd.read_parquet(PANEL).dropna(subset=["dd_merton", "vol", "mom"])
    pan = pan[pan["date"] <= pd.Timestamp("2025-10-31")]
    p, ev, ne, controls, fund = sample_frame()
    px = p[p["symbol"].isin(pan["symbol"].unique())].pivot(index="date", columns="symbol",
                                                            values="adj_close")
    ctl = pan[pan["symbol"].isin(controls)]
    q_dd, q_vol = float(ctl["dd_merton"].quantile(0.1)), float(ctl["vol"].quantile(0.9))
    books = {
        "no filter (the pre-set filter's line lies on it)": book_returns(pan, px),
        f"drop DD < {ALARM} (pre-set)": book_returns(pan, px, lambda r: r["dd_merton"] < ALARM),
        f"drop DD < {q_dd:.2f} [added]": book_returns(pan, px, lambda r: r["dd_merton"] < q_dd),
        f"drop volatility > {q_vol:.0%} [added]": book_returns(pan, px, lambda r: r["vol"] > q_vol),
    }
    excl = {"pre": int((pan["dd_merton"] < ALARM).sum()),
            "q_dd": int((pan["dd_merton"] < q_dd).sum()),
            "q_vol": int((pan["vol"] > q_vol).sum()), "rows": len(pan)}
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for j, (k, r) in enumerate(books.items()):
        g = (1 + r).cumprod()
        ax.plot(g.index, g.values, color=plots.SERIES[j], lw=2, label=k)
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 3, 4, 6, 8], ["1", "2", "3", "4", "6", "8"])
    ax.minorticks_off()
    ax.set_ylabel("Growth of ₹1 (log scale)")
    ax.set_title("Momentum book of the sample companies, with and without a filter", loc="left")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="x", visible=False)
    plots.save(fig, out_dir, "filter")
    stats = {k: book_stats(r) for k, r in books.items()}
    first = min(r.index.min() for r in books.values())
    last = max(r.index.max() for r in books.values())
    res = {"stats": stats, "excluded_rows": excl, "first": str(first.date()),
           "last": str(last.date()),
           "growth": {k.split(" (the")[0]: {"d": [x.strftime("%Y-%m") for x in r.index],
                                            "g": [round(v, 4) for v in (1 + r).cumprod()]}
                      for k, r in books.items()}}
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "filter.json").write_text(json.dumps(res, indent=1))
    out = {"period; company-months; rows dropped by DD<1.5 / DD<q10 / vol>q90": (
        f"{res['first']} to {res['last']}; {excl['rows']:,}; {excl['pre']} / {excl['q_dd']} / "
        f"{excl['q_vol']}")}
    for k, v in stats.items():
        out[f"{k}: a year / volatility / worst month / max drawdown"] = (
            f"{v['cagr']:+.1%} / {v['vol']:.1%} / {v['worst_month']:+.1%} / {v['max_dd']:+.1%}")
    return out


def report_verdict(out_dir: Path) -> dict:
    """What to use: the saved results of findings 3-6 side by side (recomputes nothing)."""
    t = json.loads((DATA / "test.json").read_text())
    ld = json.loads((DATA / "lead.json").read_text())
    f = json.loads((DATA / "filter.json").read_text())
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.4))
    sig = [("Merton distance", "dd_merton", "dd"), ("Share volatility", "vol", "vol"),
           ("Drawdown", "dd", "drawdown")]
    cols = [plots.SERIES[1], plots.SERIES[0], plots.SERIES[2]]
    a.bar([s[0] for s in sig], [t["auc"][s[1]] for s in sig], color=cols, width=0.6)
    a.set_ylim(0.5, 0.75)
    a.set_ylabel("AUC alone (0.5 = coin flip)")
    a.set_title("Ranking collapse months", loc="left")
    b.bar([s[0] for s in sig], [ld["at10"][s[2]]["warned"] for s in sig], color=cols, width=0.6)
    b.set_ylabel(f"Collapses warned (of {ld['at10']['dd']['events']})")
    b.set_title("Warnings at 10% false alarms", loc="left")
    for ax in (a, b):
        ax.grid(axis="x", visible=False)
    fig.subplots_adjust(wspace=0.28)
    plots.save(fig, out_dir, "verdict")
    m = t["main"]
    st = f["stats"]
    base = next(v for k, v in st.items() if k.startswith("no filter"))
    tight = next(v for k, v in st.items() if k.startswith("drop DD <") and "pre-set" not in k)
    return {"pre-registered test: log loss prices → + distance, p":
                f"{m['loss_base']:.4f} → {m['loss_dd']:.4f}, {m['p']:.3f} "
                f"({'pass' if m['pass'] else 'fail'})",
            "AUC alone: distance / volatility / drawdown":
                f"{t['auc']['dd_merton']:.3f} / {t['auc']['vol']:.3f} / {t['auc']['dd']:.3f}",
            "warned at 10% false alarms: distance / volatility / drawdown": " / ".join(
                str(ld["at10"][k]["warned"]) for k in ("dd", "vol", "drawdown")),
            "filter: a year and worst month, none vs distance < 10% level":
                f"{base['cagr']:+.1%}, {base['worst_month']:+.1%} vs {tight['cagr']:+.1%}, "
                f"{tight['worst_month']:+.1%}"}


REPORTS = {"model": report_model, "sample": report_sample, "test": report_test, "lead": report_lead,
           "verdict": report_verdict,
           "filter": report_filter,
           "variants": report_variants,
           "testview": report_testview}
