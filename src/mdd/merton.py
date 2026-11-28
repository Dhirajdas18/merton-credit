"""The Merton structural credit model: a company's shares are a call option on its assets V,
struck at its debt D due at T. From the market value of the shares E and their volatility σ_E,
solve for V and the asset volatility σ_V, then distance to default
DD = (ln(V/D) + (μ − σ_V²/2)T) / (σ_V√T): how many standard deviations the assets are above the
debt at T. Plus Bharath and Shumway's naive DD (no solving)."""

import numpy as np
import pandas as pd
from scipy.optimize import brentq, root
from scipy.stats import norm


def _d12(V, D, sV, r, T):
    d1 = (np.log(V / D) + (r + 0.5 * sV**2) * T) / (sV * np.sqrt(T))
    return d1, d1 - sV * np.sqrt(T)


def equity_value(V, D, sV, r, T):
    """E = V·N(d1) − D·e^{−rT}·N(d2)."""
    d1, d2 = _d12(V, D, sV, r, T)
    return V * norm.cdf(d1) - D * np.exp(-r * T) * norm.cdf(d2)


def equity_vol(V, D, sV, r, T):
    """σ_E = N(d1)·σ_V·V / E."""
    d1, _ = _d12(V, D, sV, r, T)
    return norm.cdf(d1) * sV * V / equity_value(V, D, sV, r, T)


def solve_point(E, sE, D, r, T) -> tuple[float, float]:
    """V and σ_V matching one day's E and σ_E (two equations, solved in logs)."""
    V0 = E + D * np.exp(-r * T)

    def f(x):
        V, sV = np.exp(x)
        return [equity_value(V, D, sV, r, T) / E - 1, equity_vol(V, D, sV, r, T) / sE - 1]

    sol = root(f, np.log([V0, sE * E / V0]), method="hybr", tol=1e-12)
    if np.max(np.abs(f(sol.x))) > 1e-10:  # hybr can report "no progress" at machine precision
        raise ValueError(f"no solution: {sol.message}")
    V, sV = np.exp(sol.x)
    return float(V), float(sV)


def _invert(E, D, sV, r, T) -> float:
    """Asset value with equity value E, given σ_V."""
    return brentq(lambda V: equity_value(V, D, sV, r, T) - E, E, E + D * 1.5 + 1e-9, xtol=1e-10)


def solve_iterative(E: pd.Series, D: pd.Series, r: float, T: float, tol: float = 1e-6,
                    max_iter: int = 100) -> tuple[pd.Series, float]:
    """Vassalou and Xing's iteration over a daily window: guess σ_V, invert each day's E for V,
    set σ_V to the volatility of the implied daily asset returns (annualised by calendar time),
    repeat."""
    e, d = E.to_numpy(float), D.to_numpy(float)
    gap = np.diff(E.index.to_numpy()).astype("timedelta64[D]").astype(float).mean()
    r_e = np.diff(np.log(e))
    sV = float(np.std(r_e, ddof=1) * np.sqrt(365 / gap) * e[-1] / (e[-1] + d[-1]))
    for _ in range(max_iter):
        V = np.array([_invert(a, b, sV, r, T) for a, b in zip(e, d, strict=True)])
        new = float(np.std(np.diff(np.log(V)), ddof=1) * np.sqrt(365 / gap))
        if abs(new - sV) < tol:
            sV = new
            break
        sV = new
    return pd.Series(V, E.index), sV


def dd(V, D, sV, mu, T):
    """Distance to default."""
    return (np.log(V / D) + (mu - 0.5 * sV**2) * T) / (sV * np.sqrt(T))


def pd_(dd_):
    """Default probability N(−DD)."""
    return norm.cdf(-np.asarray(dd_, float)) if np.ndim(dd_) else float(norm.cdf(-dd_))


def naive_dd(E, F, sE, r_past, T):
    """Bharath and Shumway (2008): σ_D = 0.05 + 0.25σ_E, σ_V = E/(E+F)·σ_E + F/(E+F)·σ_D,
    drift = the shares' past-year return."""
    sD = 0.05 + 0.25 * sE
    sV = E / (E + F) * sE + F / (E + F) * sD
    return (np.log((E + F) / F) + (r_past - 0.5 * sV**2) * T) / (sV * np.sqrt(T))


def mc_default_rate(V, D, sV, mu, T, n: int = 100_000, seed: int = 0) -> tuple[float, float]:
    """Share of simulated asset paths (GBM, drift μ) ending below D, and its standard error."""
    z = np.random.default_rng(seed).standard_normal(n)
    VT = V * np.exp((mu - 0.5 * sV**2) * T + sV * np.sqrt(T) * z)
    p = float(np.mean(VT < D))
    return p, float(np.sqrt(p * (1 - p) / n))
