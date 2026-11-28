"""Logistic regression (Newton, small ridge), leave-one-company-out predictions, a company-clustered
bootstrap of a mean, and the area under the ROC curve. numpy only."""

import numpy as np
import pandas as pd

RIDGE = 1e-4


def fit_logit(X: np.ndarray, y: np.ndarray, w: np.ndarray | None = None, ridge: float = RIDGE,
              iters: int = 100) -> np.ndarray:
    """Intercept then slopes, features standardised inside (slopes returned on the raw scale)."""
    X = np.asarray(X, float)
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    w = np.ones(len(X)) if w is None else np.asarray(w, float)
    b = np.zeros(Z.shape[1])
    pen = ridge * np.r_[0.0, np.ones(Z.shape[1] - 1)]
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(Z @ b, -30, 30)))
        g = Z.T @ (w * (y - p)) - pen * b * w.sum()
        H = (Z * (w * p * (1 - p))[:, None]).T @ Z + np.diag(pen) * w.sum()
        step = np.linalg.solve(H, g)
        b += step
        if np.max(np.abs(step)) < 1e-10:
            break
    slopes = b[1:] / sd
    return np.r_[b[0] - slopes @ mu, slopes]


def predict(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-np.clip(b[0] + np.asarray(X, float) @ b[1:], -30, 30)))


def log_loss(y, p) -> np.ndarray:
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def loco_predict(df: pd.DataFrame, y: str, X: list[str], group: str,
                 w: str | None = None) -> np.ndarray:
    """Each group's rows predicted by a model fitted on all other groups."""
    out = np.full(len(df), np.nan)
    g = df[group].to_numpy()
    for k in np.unique(g):
        tr, te = g != k, g == k
        b = fit_logit(df.loc[tr, X].to_numpy(), df.loc[tr, y].to_numpy(),
                      None if w is None else df.loc[tr, w].to_numpy())
        out[te] = predict(b, df.loc[te, X].to_numpy())
    return out


def cluster_bootstrap(df: pd.DataFrame, col: str, group: str, n: int = 10_000, seed: int = 0,
                      w: str | None = None) -> tuple[float, float]:
    """Mean of `col` over rows, and a two-sided p from resampling whole groups with replacement."""
    ww = np.ones(len(df)) if w is None else df[w].to_numpy(float)
    s = pd.DataFrame({"g": df[group], "x": df[col] * ww, "n": ww}).groupby("g")[["x", "n"]].sum()
    mean = float(s["x"].sum() / s["n"].sum())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(s), size=(n, len(s)))
    draws = s["x"].to_numpy()[idx].sum(1) / s["n"].to_numpy()[idx].sum(1)
    p = 2 * min((draws >= 0).mean(), (draws <= 0).mean())
    return mean, float(min(p, 1.0))


def auc(y: np.ndarray, score: np.ndarray) -> float:
    """Chance a random event row scores above a random non-event row (ties count half)."""
    y, s = np.asarray(y), np.asarray(score, float)
    r = pd.Series(s).rank().to_numpy()
    n1, n0 = (y == 1).sum(), (y == 0).sum()
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
