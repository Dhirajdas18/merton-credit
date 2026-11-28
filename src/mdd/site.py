"""The credit lab: one static page built from the committed derived data (docs/data)."""

import datetime
import json
import re
from pathlib import Path
from string import Template

from mdd import plots

FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
ICON = (
    "data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22%3E"
    "%3Cpath d=%22M1 8h3l1-4 2 8 2-6 1 2h5%22 fill=%22none%22"
    " stroke=%22%232a78d6%22 stroke-width=%221.8%22 stroke-linejoin=%22round%22/%3E"
    "%3C/svg%3E"
)
HERE = Path(__file__).parent
LAB = (HERE / "lab.html").read_text(encoding="utf-8")
CHARTS = (HERE / "charts.js").read_text(encoding="utf-8")
PAGE = Template((HERE / "page.html").read_text(encoding="utf-8"))
REPO = "https://github.com/Dhirajdas18/merton-credit"


def lab_section(d: dict) -> str:
    m = d["model"]
    lab = LAB.replace("$mcz", f"{m['mc_max_z']:.1f}")
    return (lab + test_html(d["test"]) + lead_html(d["lead"]) + variants_html(d["variants"])
            + filter_html(d["filter"]) + VERDICT + charts_js(d))


def charts_js(d: dict) -> str:
    """The results charts (charts.js), drawn in the browser from the saved numbers."""
    data = {"auc": d["test"]["auc"], "path": d["lead"]["path"], "ctl": d["lead"]["control_median"],
            "kinds": d["variants"]["groups"], "growth": d["filter"]["growth"]}
    return ('<script id="mdd-charts" type="application/json">' + json.dumps(data) + "</script>\n"
            "<script>\n" + CHARTS + "</script>")


VERDICT = """
<h3 id="verdict">What to use</h3>
<ul class="plain">
<li>To spot NSE companies heading for a collapse: share volatility and the fall from the 1-year high
do as well as distance to default, from prices alone and without any debt data.</li>
<li>Distance to default does rank risk (the calculator above shows why: more debt and jumpier shares
mean less room), but it flagged risky kinds of firms for years rather than warning of the fall.</li>
<li>If a distance number is wanted anyway, the simple (naive) formula ranks companies the same way
as the full model.</li>
<li>Banks and lenders need a different measure; deposits are not the debt Merton had in mind.</li>
</ul>"""


def filter_html(f: dict) -> str:
    """The momentum book with and without a filter."""
    rows = "".join(
        f"<tr><th scope=\"row\">{k.split(' (the')[0]}</th><td>{v['cagr']:+.1%}</td>"
        f"<td>{v['vol']:.1%}</td><td>{v['worst_month']:+.1%}</td><td>{v['max_dd']:+.1%}</td></tr>"
        for k, v in f["stats"].items())
    return f"""
<h3 id="filter">A crash filter on a momentum book</h3>
<p class="note">How to read it: each month the 20 strongest of the 65 sample companies by 12-1
momentum, held for a month ({f['first'][:7]} to {f['last'][:7]}), with no filter and with names
dropped by a filter. Half of them were chosen because they collapsed, so this is not a real
portfolio, only a way to see what each filter removes. Filters marked [added] were not set in
advance; both drop about 10% of the healthy companies’ months.</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="Crash filter">
<table class="data"><thead><tr><th scope="col">Book</th><th scope="col">A year</th>
<th scope="col">Volatility</th><th scope="col">Worst month</th><th scope="col">Worst fall</th>
</tr></thead><tbody>{rows}</tbody></table></div>
<div id="c-book" class="sim-chart" role="img"
     aria-label="Growth of one rupee in the momentum book with and without filters"></div>"""


def variants_html(v: dict) -> str:
    """Distance to default against volatility by kind of collapse."""
    rows = "".join(
        f"<tr><th scope=\"row\">{k}</th><td>{g['events']}</td><td>{g['dd']:.3f}</td>"
        f"<td>{g['vol']:.3f}</td></tr>" for k, g in v["groups"].items())
    return f"""
<h3 id="kinds">By kind of collapse</h3>
<p class="note">How to read it: how well each signal alone separates the months before a
collapse from the healthy companies’ months (0.5 is a coin flip, 1 is perfect), for collapses that
ran into the March 2020 crash, the three Adani companies in 2022, and the rest. The groups are
small, so the differences are not tested. The Merton and simple (naive) versions of distance to
default rank companies almost identically (rank correlation {v['spearman']:.2f}).</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="By kind of collapse">
<table class="data"><thead><tr><th scope="col">Collapses</th><th scope="col">Collapse months</th>
<th scope="col">Distance to default</th><th scope="col">Share volatility</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<div id="c-kinds" class="sim-chart short" role="img"
     aria-label="AUC of distance to default and volatility by kind of collapse"></div>"""


def lead_html(r: dict) -> str:
    """Warnings and false alarms: the pre-registered level and a common false-alarm rate."""
    rows = []
    for k, name in (("dd", "Distance to default"), ("vol", "Share volatility"),
                    ("drawdown", "Drawdown from the 1-year high")):
        a, b = r[k], r["at10"][k]
        rows.append(f"<tr><th scope=\"row\">{name}</th><td>{a['warned']} of {a['events']}</td>"
                    f"<td>{b['warned']} of {b['events']}</td></tr>")
    return f"""
<h3 id="lead">Warnings before the fall</h3>
<p class="note">How to read it: how many collapses had an alarm in the 12 months before their
fall began. Middle column: the level fixed in advance (distance to default below 1.5; volatility
and drawdown set to the same false-alarm rate, which here is zero). Right column, added after seeing
that 1.5 never fires: each signal set so that 10% of the healthy companies’ months are false
alarms.</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="Warnings before the fall">
<table class="data"><thead><tr><th scope="col">Signal</th><th scope="col">Pre-set level</th>
<th scope="col">At 10% false alarms</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="note">Below: the median distance to default of collapse firms in the months around the
start of their fall, against the control firms’ median and the pre-set alarm level.</p>
<div id="c-path" class="sim-chart short" role="img"
     aria-label="Median distance to default of collapse firms around the fall"></div>"""


def test_html(t: dict) -> str:
    """The pre-registered test and its versions beside it."""
    rows = []
    for k, name in (("main", "Merton distance to default (the test)"), ("naive", "Naive distance"),
                    ("excl_tags", "Without the COVID and Adani firms"),
                    ("weighted", "Weighted to the whole universe")):
        r = t[k]
        rows.append(f"<tr><th scope=\"row\">{name}</th><td>{r['loss_base']:.4f}</td>"
                    f"<td>{r['loss_dd']:.4f}</td><td>{r['p']:.3f}</td></tr>")
    m = t["main"]
    return f"""
<h3 id="test">Did distance to default warn earlier than prices?</h3>
<p class="note">How to read it: a model using only price signals (volatility, drawdown, momentum,
size) against the same model plus distance to default, each company judged by a model fitted on the
other companies ({m['rows']:,} company-months, {m['events']} of them followed by a fall of 75% or
more within a year). Lower forecast loss is better. The rule set in advance: better, with p below
0.05. Result: {"passed" if m["pass"] else "not passed"}.</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="Test results">
<table class="data"><thead><tr><th scope="col">Version</th><th scope="col">Loss, prices only</th>
<th scope="col">Loss, with distance</th><th scope="col">p</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<div id="c-auc" class="sim-chart short" role="img"
     aria-label="How well each signal alone ranks collapse months"></div>"""


def method_section(_: dict) -> str:
    return """<ul class="plain">
<li>Merton: the shares are a call option on the company’s assets V, struck at its debt D due in
one year. From the shares’ market value and volatility the model solves for V and the assets’
volatility, then the distance to default is how many standard deviations V sits above D at the
horizon.</li>
<li>Rate 6.5% a year; the assets are assumed to grow at that rate when turning distance into a
chance of default (N(−distance)).</li>
<li>Naive version (Bharath and Shumway): no solving; the assets’ volatility is a weighted mix of
the shares’ volatility and a rule-of-thumb debt volatility.</li>
</ul>"""


SECTIONS = [
    ("Credit lab", "Work out a company’s distance to default. Research only, not investment "
     "advice.", lab_section),
    ("Method and caveats", "How the numbers are built.", method_section),
]


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def build_html(d: dict) -> str:
    parts, nav = [], []
    for title, blurb, make in SECTIONS:
        sid = _slug(title)
        nav.append(f'<li><a href="#{sid}">{title}</a></li>')
        parts.append(f'<section id="{sid}">\n<h2>{title}</h2>\n<p>{blurb}</p>\n{make(d)}\n'
                     "</section>")
    dk, s = plots.DARK, plots.SERIES
    return PAGE.substitute(
        updated=datetime.date.today().strftime("%d %b %Y").lstrip("0"),
        icon=ICON, font=FONT, repo=REPO,
        surface=plots.SURFACE, text=plots.TEXT, text2=plots.TEXT_2, grid=plots.GRID,
        accent=s[0], accent2=s[1], green=s[2], violet=s[6], muted=plots.MUTED,
        d_surface=dk[plots.SURFACE], d_text=dk[plots.TEXT], d_text2=dk[plots.TEXT_2],
        d_grid=dk[plots.GRID], d_accent=dk[s[0]], d_accent2=dk[s[1]], d_green=dk[s[2]],
        d_violet=dk[s[6]], d_muted="#6b6a64",
        nav="\n".join(nav), sections="\n".join(parts),
    )
