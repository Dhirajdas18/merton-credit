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
- [x] The sample, debt from annual reports, and the pre-registered test
- [x] The once-only test: does distance to default add warning beyond price signals?
- [x] Lead time and false alarms
- [x] Merton against the naive version; lenders; COVID and Adani cases
- [x] A crash filter on a momentum book
- [x] What to use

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

### 2. 33 collapses and 33 controls, with debt read from 401 annual reports

<a href="docs/img/sample.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/sample.png"><img src="docs/img/sample.gif" alt="Left: number of non-financial collapses by the year the fall began, most in 2014 and 2017 to 2019 and three in 2022. Right: share of sample company-months with debt and share data, 95% or more in every year" width="720"></picture></a>

The sample is set by rule, not by hindsight. Of 530 stocks ever in the universe (2014 to 26 Nov 2025), 48 fell
75% or more within the following 252 trading days while in it; leaving out the financials sector (banks,
NBFCs, insurers and the like, whose debt is the raw material of their business), 33 remain. 33 controls are
drawn from the non-event, non-financial stocks with a fixed seed, matched on the year they entered the
universe. NSE publishes no machine-readable debt figures before 2025, so each company's borrowings and share
count were read from its own annual reports (consolidated where reported; non-current plus current
borrowings plus current maturities), one report every other year with the comparative year beside it, every
figure checked against the report text. A figure counts as known 60 days after its financial year ends (the
SEBI deadline for annual results) and is used for at most 18 months.

- **Coverage is near complete.** 3,595 of 3,652 in-universe company-months (98.4%) have point-in-time debt
  and shares; the lowest year is 95.3%.
- **The inputs check out.** Market value from lake prices × reported shares matches the market value 8
  companies printed in their own reports to within 0.3%.
- **The collapses cluster.** 21 of the 33 began in 2017-2019, and 7 ran into the March 2020 crash; 3 are
  the Adani companies in 2022. Both groups are tagged and shown separately later.
- **The test is fixed in advance.** Every choice (inputs, the price-signal baseline, the out-of-sample
  scheme, the pass rule) is in [`runs/preregistration.md`](runs/preregistration.md), pushed before distance
  to default was computed for any real company.
- **Caveats on the debt table.** 314 of the 738 balance-sheet dates come from the next year's report (the
  comparative column), so a later restatement can show through; 28 rows note one, mostly the switch to Ind AS.
  Reviewers left out three items the pre-registered definition would include: debt of businesses held for sale
  (Jaiprakash, 2021-24), term loans from others (CG Power, 2019-20) and optionally convertible debentures
  outside borrowings (Future Retail, 2016-17). Market value uses the dividend-adjusted price between reports,
  a drift of a few percent at most.

### 3. Distance to default adds nothing beyond price signals

<a href="docs/img/test.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/test.png"><img src="docs/img/test.gif" alt="How well each signal alone ranks months followed by a collapse: share volatility 0.692, Merton distance to default 0.673, naive distance 0.657, drawdown 0.650, smaller market value 0.580, weak momentum 0.514" width="720"></picture></a>

Run once, exactly as pre-registered ([`runs/preregistration.md`](runs/preregistration.md), result in
[`runs/test.json`](runs/test.json)). At each month-end a company was in the universe, distance to default comes
from its market value, its shares' volatility over the past 252 days and its point-in-time borrowings (6.5%
rate, one-year horizon; debt below 1% of market value is set to 1%, so the model is defined). A logistic model
of price signals only (volatility, drawdown from the 1-year high, 12-1 momentum, size) is compared with the
same model plus distance to default, each company's months forecast by a model fitted on the other companies;
the label is a fall of 75% or more within the next 252 trading days.

- **The test fails.** Forecast loss goes from 0.1919 with prices only to 0.1929 with distance to default
  added (p 0.784; company-clustered bootstrap), over 3,372 company-months from 65 companies, 165 of them
  followed by a collapse.
- **Every version agrees.** The naive distance (+0.0007, p 0.845), leaving out the COVID-window and Adani
  firms (+0.0010, p 0.940) and weighting to the whole universe (+0.0006, p 0.822) all fail too.
- **Alone, it ranks risk, but no better than volatility.** Its AUC is 0.673 against 0.692 for share
  volatility and 0.650 for drawdown, and adding it to the price signals changes nothing.
- **Many companies have almost no debt.** In 918 of the 3,652 company-months, borrowings were below 1% of
  market value, so distance to default there measures share volatility alone.

### 4. Collapse firms looked risky all along, but no earlier by distance to default than by price

<a href="docs/img/lead.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/lead.png"><img src="docs/img/lead.gif" alt="Median distance to default of collapse firms from 24 months before to 12 months after the fall began: about 4 to 5 before, dropping to under 3 after; control firms' median is 9.7; the pre-set alarm level of 1.5 is never reached" width="720"></picture></a>

From the test's monthly rows (nothing refitted), the pre-registered alarm is distance to default below 1.5;
a collapse counts as warned if that happened in the 12 months before its fall began. Collapses with fewer than
6 month-ends of inputs before the fall cannot be judged (those that began before a year of returns existed,
and five with gaps in their debt or price data), leaving 19. Volatility and drawdown alarms are set to the same false-alarm rate among the
control companies.

- **The pre-set alarm almost never fires.** No collapse dropped below 1.5 in the year before its fall, and
  one control month did (0.05% of them); the volatility and drawdown alarms at that rate warned of 1 and 2 of 19.
- **Collapse firms sat lower all along.** Their median distance to default was 4.31 a year before the fall,
  5.25 six months before and 4.44 when it began, against 9.70 for the controls' months; it dropped only once
  the fall was under way.
- **At a common false-alarm rate, distance to default is no better.** Setting each signal so that 10% of
  control months are false alarms (added after seeing that 1.5 never fires): distance to default warned of
  8 of 19 collapses, volatility 10 and drawdown 10, with median leads of 11.5, 11.4 and 8.3 months.

### 5. Merton and the simple version agree; by kind of collapse neither distance nor volatility wins everywhere

<a href="docs/img/variants.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/variants.png"><img src="docs/img/variants.gif" alt="AUC of distance to default and share volatility against the control companies for three kinds of collapse: other collapses 0.750 and 0.764, COVID-window 0.602 and 0.523, Adani 2022 0.716 and 0.881" width="720"></picture></a>

From the test's monthly rows. Differences in AUC come with 95% ranges from resampling whole companies.

- **The full model and the shortcut rank companies the same way.** Merton and naive distance to default have
  a rank correlation of 0.940; Merton's AUC is 0.016 higher, with a range of −0.028 to +0.058.
- **Against volatility, no difference.** Merton's AUC minus volatility's is −0.020, range −0.133 to +0.072.
- **By kind of collapse it varies, on few months.** Other collapses (119 collapse months): distance 0.750,
  volatility 0.764. Falls that ran into the March 2020 crash (22): 0.602 and 0.523. The Adani companies in
  2022 (24): 0.716 and 0.881. These groups are small and the differences are not tested.
- **Lenders are left out by design.** 15 of the 48 collapses were banks or lenders (Allahabad Bank, DCB Bank,
  Dhani, DHFL, Edelweiss, Indian Bank, IndusInd Bank, Piramal, PNB Housing, RBL Bank, Reliance Capital, Repco
  Home, Sammaan Capital, Srei, Yes Bank). Their debt is mostly deposits and funding they lend on, so the
  Merton default point means something different; no debt figures were collected for them.

### 6. As a crash filter, distance to default costs return without cutting the worst losses

<a href="docs/img/filter.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/filter.png"><img src="docs/img/filter.gif" alt="Growth of one rupee in a momentum book of the 65 sample companies with data, 2014 to 2025, with no filter and the same with the pre-set filter, and lower lines when dropping names with distance to default below 4.07 or volatility above 46%" width="720"></picture></a>

Each month-end the book holds the 20 sample companies (65 with data; Punj Lloyd was never in the universe at
a month-end) with the strongest 12-1 momentum, equal weight, for a
month (February 2014 to October 2025; a stock that stops trading earns its return to its last close). Half of
them were chosen because they collapsed, so this is not a real portfolio, only a way to see what a filter
removes. The pre-set filter drops names with distance to default below 1.5; two filters added after finding 4
drop names below the level that 10% of control months reach, for distance to default and for volatility.

- **The pre-set filter does nothing.** It drops 33 of 3,580 company-months; the book returns +19.7% a year
  against +19.8% without it, with the same worst month (−20.7%) and worst fall (−43.7%).
- **A tighter filter costs return.** Dropping distance below 4.07 lowers the return to +16.2% a year and
  volatility to 20.3%, but the worst month gets worse (−24.3%) and the worst fall barely moves (−42.5%).
- **Volatility does the same job.** Dropping volatility above 46%: +17.5% a year, 20.0% volatility, worst
  month −23.2%, worst fall −44.2%.

### 7. What to use: price signals, not distance to default

<a href="docs/img/verdict.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/verdict.png"><img src="docs/img/verdict.gif" alt="Left: AUC alone for ranking collapse months, Merton distance 0.673, share volatility 0.692, drawdown 0.650. Right: collapses warned of 19 at a 10% false-alarm rate, distance 8, volatility 10, drawdown 10" width="720"></picture></a>

The saved results of findings 3 to 6 side by side (`mdd report verdict` reads them and recomputes nothing).

- **To flag a coming collapse, use the price.** The pre-registered test failed (forecast loss 0.1919 with
  price signals only, 0.1929 with distance to default added, p 0.784). Alone, distance to default ranks
  collapse months at AUC 0.673 against 0.692 for volatility and 0.650 for drawdown.
- **As a warning, it is no earlier.** At a 10% false-alarm rate it warned of 8 of 19 collapses; volatility
  and drawdown warned of 10 each.
- **As a filter, it costs return.** Dropping names below the 10% level takes a momentum book of the sample
  from +19.8% to +16.2% a year, and the worst month from −20.7% to −24.3%.
- **What the model is good for here.** Seeing how debt and share volatility combine into one distance
  (the calculator); in 918 of the 3,652 sample company-months debt was under 1% of market value, where the
  distance is little more than share volatility.

## Quick start

```bash
uv sync
MDD_LAKE_DIR=/path/to/lake uv run mdd report sample   # topics: model, sample, testview, lead, variants, filter, verdict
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
- `src/mdd/sample.py`: the rule-based events, the financials list, the seeded control draw.
- `src/mdd/panel.py`, `logit.py`: the test's monthly rows, labels and signals; logistic regression,
  leave-one-company-out, company bootstrap, AUC.
- `src/mdd/inputs.py`: point-in-time debt and shares (60-day lag, 18-month carry), split-safe market value.
- `src/mdd/reports.py`, `plots.py`, `site.py`: report numbers and charts, chart style, the lab page.
- Conventions: one-year horizon, 6.5% rate, volatility annualised by calendar time.
- Data: NSE lake prices; debt from companies' annual reports (local only).
- Charts: every chart is a PNG plus an animated GIF made by `mdd report`.

Research only, not investment advice. MIT licence.
