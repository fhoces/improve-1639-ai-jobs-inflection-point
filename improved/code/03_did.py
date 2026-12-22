"""Equation (1) (Tables 4 and 6), Equation (2) (Table 7) and the interactions of Tables 13 and 14.

Outcome: log(1 + focal jobs) or log(1 + focal earnings) of worker i in month t. Worker and month fixed effects,
tenure as control, errors clustered by worker (p. 18). Tenure is dropped when the fixed effects absorb it, which
happens when every worker registered before the first month.

Usage: python3 03_did.py --panel PANEL.csv --matched MATCHED.csv --out TABLE.csv
       [--model static|event] [--by none|us|experienced] [--log log1p|ihs] [--weights none|matches]
       [--correction reghdfe|none] [--after 2023-01] [--us "United States"]
"""
import argparse
import numpy as np
import pandas as pd
from io_util import read_input

OUTCOMES = [("log(Fjobnum)", "fjobnum"), ("log(Fjobearn)", "fjobearn")]


def demean(M, codes, w, tol=1e-11, maxit=5000):
    """Weighted alternating projections on the groupings in codes."""
    M = np.array(M, dtype=float, copy=True)
    tot = [np.bincount(c, weights=w) for c in codes]
    for _ in range(maxit):
        delta = 0.0
        for c, n in zip(codes, tot):
            for j in range(M.shape[1]):
                g = np.bincount(c, weights=w * M[:, j]) / n
                M[:, j] -= g[c]
                delta = max(delta, np.abs(g).max())
        if delta < tol:
            return M
    raise RuntimeError("demeaning did not converge")


def twfe(y, X, worker, month, w=None, correction="reghdfe"):
    """OLS with worker and month effects absorbed; sandwich errors clustered by worker.
    'reghdfe': G/(G-1) x (N-1)/(N-K), K = regressors plus month effects (worker effects are nested)."""
    w = np.ones(len(y)) if w is None else np.asarray(w, dtype=float)
    i, t = pd.factorize(worker)[0], pd.factorize(month)[0]
    Z = demean(np.column_stack([y, X.values]), [i, t], w)
    size = np.abs(X.values - X.values.mean(0)).max(0)
    keep = np.abs(Z[:, 1:]).max(0) > 1e-7 * np.maximum(size, 1)
    names, yt, Xt = X.columns[keep], Z[:, 0], Z[:, 1:][:, keep]
    if np.linalg.matrix_rank(Xt) < Xt.shape[1]:
        raise SystemExit("regressors are collinear after the fixed effects")
    A = np.linalg.inv(Xt.T @ (w[:, None] * Xt))
    b = A @ Xt.T @ (w * yt)
    e = yt - Xt @ b
    G, N = i.max() + 1, len(yt)
    S = np.zeros((G, Xt.shape[1]))
    np.add.at(S, i, Xt * (w * e)[:, None])
    V = A @ S.T @ S @ A
    K = Xt.shape[1] + t.max() + 1
    if correction == "reghdfe":
        V *= G / (G - 1) * (N - 1) / (N - K)
    k_all = Xt.shape[1] + G + t.max()
    r2 = 1 - (w * e ** 2).sum() / (w * (y - np.average(y, weights=w)) ** 2).sum()
    return pd.DataFrame({"term": names, "coef": b, "se": np.sqrt(np.diag(V))}).assign(
        observations=N, workers=G, adj_r2=1 - (1 - r2) * (N - 1) / (N - k_all))


def design(p, model, by, after):
    post = (p["month"] >= after).astype(int)
    X = pd.DataFrame(index=p.index)
    if model == "static":
        did = p["treat"] * post
        if by != "none":
            X[f"{by} x ChatGPT"] = p[by] * did
        X["ChatGPT"] = did
        if by != "none":
            X[f"{by} x After"] = p[by] * post
    else:
        months = sorted(p["month"].unique())
        first = sum(m < after for m in months)  # months before the release
        for k, m in enumerate(months):
            if k - first != -1:  # the last month before the release is the baseline (p. 21)
                X[f"RelTime{k - first:+d}"] = p["treat"] * (p["month"] == m)
    X["tenure"] = p["tenure"]
    return X.astype(float)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--panel", required=True)
    a.add_argument("--matched", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--model", default="static", choices=["static", "event"])
    a.add_argument("--by", default="none", choices=["none", "us", "experienced"])
    a.add_argument("--log", default="log1p", choices=["log1p", "ihs"])
    a.add_argument("--weights", default="none", choices=["none", "matches"])
    a.add_argument("--correction", default="reghdfe", choices=["reghdfe", "none"])
    a.add_argument("--after", default="2023-01", help="first month after the release in the panel")
    a.add_argument("--us", default="United States", help="how the country field names the United States")
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()
    if o.model == "event" and o.by != "none":
        a.error("--by belongs to the static model")

    m = read_input(o.matched, dtype={"worker_id": str})
    p = read_input(o.panel, dtype={"worker_id": str, "month": str}).merge(m, on="worker_id", validate="m:1")
    if p["worker_id"].nunique() != len(m):
        raise SystemExit("some matched workers are not in the panel")
    if o.by == "us":
        if not (p["country"] == o.us).any():
            raise SystemExit(f"no worker with country {o.us!r}")
        p["us"] = (p["country"] == o.us).astype(int)
    if o.by == "experienced":  # above the median of the matched workers (p. 36)
        p["experienced"] = (p["acc_fjobnum"] > m["acc_fjobnum"].median()).astype(int)
    X = design(p, o.model, o.by, o.after)
    f = np.log1p if o.log == "log1p" else np.arcsinh
    w = p["times_matched"].values if o.weights == "matches" else None
    res = pd.concat([twfe(f(p[c].values.astype(float)), X, p["worker_id"], p["month"], w, o.correction)
                     .assign(outcome=label) for label, c in OUTCOMES])
    res = res[["outcome", "term", "coef", "se", "observations", "workers", "adj_r2"]]
    res.to_csv(o.out, index=False)
    if not o.quiet:
        print(res.to_string(index=False))


if __name__ == "__main__":
    main()
