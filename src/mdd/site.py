"""The credit lab: one static page built from the committed derived data (docs/data)."""

import datetime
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
PAGE = Template((HERE / "page.html").read_text(encoding="utf-8"))
REPO = "https://github.com/Dhirajdas18/merton-credit"


def lab_section(d: dict) -> str:
    m = d["model"]
    lab = LAB.replace("$mcz", f"{m['mc_max_z']:.1f}")
    return lab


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
