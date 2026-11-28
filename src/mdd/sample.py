"""The sample, by rule: every universe stock that fell 75% or more within the next 252 trading days
while in the universe (an event firm), and a seeded random draw of non-event stocks as controls.
Lenders (banks, NBFCs, housing finance, insurers, financial conglomerates) are set aside: their debt
is the raw material of their business, which the Merton model doesn't describe."""

import numpy as np
import pandas as pd

FALL, WINDOW = 0.75, 252
SEED = 20261128
# The financials sector, set aside (as academic default studies drop financial-industry
# codes): banks, NBFCs, housing finance, insurers, asset managers, brokers, exchanges,
# depositories, registrars, rating agencies, financial holding companies. Hand list over every
# symbol ever in the universe to Nov 2025.
FINANCIALS = set("""
ALBK ANDHRABANK AUBANK AXISBANK BANDHANBNK BANKBARODA BANKINDIA CANBK CENTRALBK CUB DCBBANK DENABANK
EQUITASBNK FEDERALBNK HDFCBANK ICICIBANK IDBI IDFCFIRSTB INDIANB INDUSINDBK INGVYSYABK IOB J&KBANK
KARURVYSYA KOTAKBANK KTKBANK MAHABANK ORIENTBANK PNB RBLBANK SBIN SYNDIBANK UCOBANK UJJIVANSFB
UNIONBANK YESBANK
ABCAPITAL BAJAJFINSV BAJAJHLDNG BAJFINANCE BHARATFIN CANFINHOME CAPF CHOLAFIN CREDITACC DHANI DHFL
EDELWEISS EQUITAS GRUH HDFC HUDCO IDFC IFCI IREDA IRFC JIOFIN JMFINANCIL JSWHL LICHSGFIN LTF M&MFIN
MANAPPURAM MUTHOOTFIN PAYTM PEL PFC PFS PNBHOUSING POONAWALLA RECLTD RELCAPITAL RELIGARE REPCOHOME
SAMMAANCAP SBICARD SHRIRAMFIN SREINFRA UJJIVAN
HDFCLIFE ICICIGI ICICILIFE LICI MFSL POLICYBZR SBILIFE
ANGELONE BSE CAMS CARERATING CDSL HDFCAMC ISEC KFINTECH MCX MOTILALOFS NAM-INDIA
""".split())


def events(panel: pd.DataFrame) -> pd.DataFrame:
    """Symbol, first day a ≥ 75% fall followed within 252 trading days (while in the universe), and
    the worst such fall."""
    rows = []
    for s, g in panel.sort_values("date").groupby("symbol"):
        c = g.set_index("date")["adj_close"].dropna()
        inu = g.set_index("date")["in_uni"].reindex(c.index).fillna(False).astype(bool)
        ahead = c[::-1].rolling(WINDOW + 1, min_periods=1).min()[::-1] / c - 1
        hit = ahead[inu & (ahead <= -FALL)]
        if len(hit):
            rows.append({"symbol": s, "first_day": hit.index[0], "worst": float(ahead[inu].min())})
    return pd.DataFrame(rows, columns=["symbol", "first_day", "worst"])


def first_year(panel: pd.DataFrame) -> pd.Series:
    """Year each stock first entered the universe."""
    return panel[panel["in_uni"].astype(bool)].groupby("symbol")["date"].min().dt.year


def draw_controls(panel: pd.DataFrame, ev: pd.DataFrame, n: int, seed: int = SEED) -> list[str]:
    """n non-event, non-financial universe stocks, drawn with a fixed seed so that their first years
    in the universe follow the event firms' (proportional strata, remainder by largest share)."""
    fy = first_year(panel)
    pool = fy[~fy.index.isin(set(ev["symbol"]) | FINANCIALS)]
    ev_fy = fy[fy.index.isin(ev["symbol"]) & ~fy.index.isin(FINANCIALS)]
    target = ev_fy.value_counts(normalize=True)
    if target.empty:
        target = pool.value_counts(normalize=True)
    want = (target * n).round().astype(int)
    while want.sum() != n:  # fix rounding on the largest stratum
        want[target.idxmax()] += 1 if want.sum() < n else -1
    rng = np.random.default_rng(seed)
    out = []
    for year, k in sorted(want.items()):
        cand = sorted(pool[pool == year].index)
        take = min(k, len(cand))
        out += list(rng.choice(cand, size=take, replace=False)) if take else []
    rest = sorted(set(pool.index) - set(out))  # thin strata: fill from the rest
    out += list(rng.choice(rest, size=n - len(out), replace=False)) if len(out) < n else []
    return sorted(str(x) for x in out)
