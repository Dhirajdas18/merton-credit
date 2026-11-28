# Pre-registration: the distance-to-default test

Written and pushed on 2026-11-28, **before distance to default was computed for any real company**. Code at
commit `f1f4e92`; local debt table `data/fundamentals.csv` (738 company balance-sheet dates, 66 companies),
SHA-256 starting `1c6de94a7e9edd76`. The test runs once (`mdd report test`), writes `runs/test.json` and
refuses to run again.

## Sample (fixed in finding 2)
- 530 stocks ever in the universe (2014-01-06 to 2025-11-26). Event firm: fell 75% or more within the next
  252 trading days while in the universe: 48, of which 33 non-financial (the sample's events).
- 33 controls: non-event, non-financial universe stocks, seeded draw (seed 20261128), matched on first year
  in the universe. Financials (banks, NBFCs, housing finance, insurers, asset managers, brokers, exchanges,
  depositories, registrars, rating agencies, financial holding companies) are left out.
- Tags: 7 event firms whose fall began 2019-03-01 to 2020-03-31 ("covid"), 3 Adani firms ("adani").

## Inputs at each month-end t (company in the universe that day)
- **E** = close_t × shares, carried across later splits and bonuses with the adjusted price (`market_cap`).
- **σ_E** = standard deviation of the last 252 daily log returns of adj_close, × √(365 / mean calendar
  days between them); at least 200 returns, else the month is dropped.
- **D** = total borrowings (₹ crore): non-current + current + current maturities when shown separately;
  consolidated where reported; earliest report showing the date; known from financial-year end + 60 days;
  used for at most 18 months after that.
- If D < 1% of E (little or no debt), D = 1% of E (so the model is defined); counted and reported.
- r = 6.5% a year, T = 1 year, μ = r. Merton two-equation solve on (E, σ_E, D) at t (`solve_point`); if it
  fails, the month is dropped and counted. **DD capped to [−5, 10].**
- Naive DD (Bharath–Shumway) beside: same E, σ_E, D; drift = the past 252 trading days' log return.

## Label
y_t = 1 if min(adj_close over the next 252 trading days) / adj_close_t ≤ 0.25, else 0. Only month-ends whose
252-day window ends by 2025-11-26 are scored.

## Models
- **Baseline (price signals):** σ_E; drawdown from the 252-day high (adj_close_t / max − 1); 12-1 momentum
  (adj_close_{t−21} / adj_close_{t−252} − 1); log E.
- **Challenger:** baseline + DD (Merton, capped).
- Logistic regression with intercept, features standardised on the training rows, ridge penalty 1e-4,
  Newton iterations to convergence; unweighted (the sample is case-control at the company level).
- **Out of sample by company:** each company's months are scored by models fitted on all other companies.

## The test (pass rule)
Per scored month: loss = log loss of the challenger − log loss of the baseline. Mean over all scored months.
Company-clustered bootstrap (resample the 66 companies with replacement, 10,000 draws, seed 20261128) of that
mean; p = 2 × min(share of draws ≥ 0, share ≤ 0). **Pass: mean < 0 and p < 0.05.**

## Reported beside, deciding nothing
- The same test with the naive DD; with covid- and adani-tagged event firms excluded; with control rows
  weighted to the universe's base rate (non-event non-financial universe stocks ÷ 33).
- Area under the ROC curve of DD alone and of each price signal alone.
- Lead time and false alarms (finding 4): first month DD < 1.5 before each event vs. share of control months
  below 1.5.
- Crash filter (finding 6): a momentum book (top 20 by 12-1 momentum among the 66, monthly) with and without
  names whose DD < 1.5.

If the run crashes before printing anything, the code may be fixed and run again, with the fix committed and
noted here.

## Addendum (before the run), code at `12658e6`
- **Label for stocks that stopped trading:** the window is the stock's own next 252 trading days, as in the
  sample's event rule. If the stock stopped trading (its data ends more than 30 days before 26 Nov 2025), the
  month is scored on the closes it had; otherwise a month is scored only when 252 trading days follow.
  Without this, suspended or delisted collapses would silently drop out.
- **Weighted version (beside):** the weight multiplies both the fit and the scored loss.

## Note after the run (final review, 2026-11-29)
- The test ran on 65 companies: Punj Lloyd (a control) was in the universe on 8 days in June 2014 and at no
  month-end, so it has no rows.
- Disclosed in the README: 314 of 738 debt dates come from the next year's comparative column (restatements
  can show through); three reviewer exclusions outside the D definition (held-for-sale debt, Jaiprakash
  2021-24; term loans from others, CG Power 2019-20; OCDs outside borrowings, Future Retail 2016-17);
  dividend-adjusted price drift in market value. None changes the result (any leak would favour DD).
