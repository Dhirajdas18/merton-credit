# Merton Credit

[![CI](https://github.com/Dhirajdas18/merton-credit/actions/workflows/ci.yml/badge.svg)](https://github.com/Dhirajdas18/merton-credit/actions/workflows/ci.yml)
[![Dashboard](https://github.com/Dhirajdas18/merton-credit/actions/workflows/pages.yml/badge.svg)](https://dhirajdas18.github.io/merton-credit/)

The Merton credit model built from scratch and tested on NSE companies that collapsed: would distance to default
have warned earlier than price and volatility? (NSE prices 2014 – Nov 2025 and debt from the companies' own
annual reports, kept locally; only derived results are committed.)

**Live credit lab: [dhirajdas18.github.io/merton-credit](https://dhirajdas18.github.io/merton-credit/)**, enter a
company's share value, share volatility and debt and get its distance to default.

## Features

- [x] The Merton model and the naive distance to default from scratch, checked on made-up companies
- [ ] The sample, debt from annual reports, and the pre-registered test
- [ ] The once-only test: does distance to default add warning beyond price signals?
- [ ] Lead time and false alarms
- [ ] Merton against the naive version; lenders; COVID and Adani cases
- [ ] A crash filter on a momentum book
- [ ] What to use

## Findings

### 1. Built from scratch, the model recovers known companies exactly

<a href="docs/img/model.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/model.png"><img src="docs/img/model.gif" alt="Distance to default falling as debt rises from 0.05 to 5 times the shares' market value, for share volatilities of 25%, 40% and 60%; higher volatility gives lower distance at every debt level" width="720"></picture></a>

In Merton's model a company's shares are a call option on its assets, struck at its debt due in one year. Given
the shares' market value and volatility and the debt, the model solves two equations for the assets' value and
volatility; the distance to default is how many standard deviations the assets sit above the debt one year out,
and N(−distance) the chance of default when the assets grow at the 6.5% rate. A second solver (Vassalou and
Xing) rebuilds a daily asset-value path by iterating on the assets' volatility. Bharath and Shumway's naive
distance skips the solving. Everything is checked on made-up companies where the answer is known.

- **The two-equation solver is exact.** On 6 made-up companies (debt 20 to 80% of assets, asset volatility
  15 or 30%) it recovers asset value and volatility to 6.7e-16.
- **The daily solver works.** On 5 simulated 3-year paths it finds the assets' volatility within 0.77% of
  each path's own.
- **The default chance is right.** Against 200,000 simulated asset paths, the largest gap is 2.0 standard
  errors (3 companies).
- **The naive version is lower.** A company with shares worth 100, debt of 100 and 40% share volatility has
  a distance of 3.41 by the model and 2.62 by the naive formula.

## Quick start

```bash
uv sync
uv run mdd report model              # topics: model
uv run python scripts/build_site.py  # site/index.html from docs/data
uv run pytest
```

Real-company topics will need the NSE lake (`MDD_LAKE_DIR`) and a local debt table; neither is committed, and
nothing after 26 Nov 2025 is read. Tests run on made-up cases; one runs the calculator's formulas in node against
Python.

## Design

- `src/mdd/merton.py`: equity value and volatility, the two-equation and daily iterative solvers, distance to
  default, the naive distance, a Monte Carlo check.
- `src/mdd/data.py`: the lake reader, filtered at read time to 26 Nov 2025.
- `src/mdd/reports.py`, `plots.py`, `site.py`: report numbers and charts, chart style, the lab page.
- Conventions: one-year horizon, 6.5% rate, volatility annualised by calendar time.
- Data: NSE lake prices; debt from companies' annual reports (local only).
- Charts: every chart is a PNG plus an animated GIF made by `mdd report`.

Research only, not investment advice. MIT licence.
