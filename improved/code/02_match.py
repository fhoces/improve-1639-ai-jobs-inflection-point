"""Propensity score matching and the balance test (pp. 18 to 20, Tables 3 and 5).

Score: logit of treated on log accumulated focal jobs, log experience, log average price, log average hourly
rate and average rating (note to Table 3 for the logs). Common support, then 1:1 nearest neighbor within a caliper.
Calipers printed in the paper: 0.0002 (translation, p. 18) and 0.000046 (web development, p. 20).

Usage: python3 02_match.py --covariates COV.csv --treated translation --caliper 0.0002 --out MATCHED.csv
       --balance BALANCE.csv [--control construction] [--model logit|probit] [--replacement yes|no]
       [--support treated|none] [--missing drop|flag]
"""
import argparse
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from io_util import read_input

LOGGED = ["acc_fjobnum", "acc_experience", "avg_fjobprice", "avg_fhourprice"]
COVS = LOGGED + ["avg_fjobrating"]


def nearest(pt, pc, caliper, replacement):
    """Index of the nearest control for each treated score, or -1. Ties: the first control in worker order."""
    out = np.full(len(pt), -1)
    free = np.ones(len(pc), dtype=bool)
    for i, s in enumerate(pt):
        d = np.where(free, np.abs(pc - s), np.inf)
        k = int(np.argmin(d))
        if d[k] <= caliper:
            out[i] = k
            if not replacement:
                free[k] = False
    return out


def wmean_var(x, w):
    m = np.average(x, weights=w)
    return m, (w * (x - m) ** 2).sum() / (w.sum() - 1)


def compare(d, w, label):
    """Means, p-value of a t test (equal variances) and standardized difference, one row per covariate."""
    rows, t = [], d["treat"].values == 1
    for c in COVS:
        x, w_ = d[c].values, np.asarray(w, dtype=float)
        mt, vt = wmean_var(x[t], w_[t])
        mc, vc = wmean_var(x[~t], w_[~t])
        nt, nc = w_[t].sum(), w_[~t].sum()
        sp = ((nt - 1) * vt + (nc - 1) * vc) / (nt + nc - 2)
        tt = (mt - mc) / np.sqrt(sp * (1 / nt + 1 / nc))
        rows.append({"sample": label, "variable": c, "mean_treated": mt, "mean_control": mc,
                     "p_value": 2 * stats.t.sf(abs(tt), nt + nc - 2), "std_diff": (mt - mc) / np.sqrt((vt + vc) / 2)})
    return rows


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--covariates", required=True)
    a.add_argument("--treated", required=True)
    a.add_argument("--control", default="construction")
    a.add_argument("--caliper", type=float, required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--balance", required=True)
    a.add_argument("--model", default="logit", choices=["logit", "probit"])
    a.add_argument("--replacement", default="yes", choices=["yes", "no"])
    a.add_argument("--support", default="treated", choices=["treated", "none"])
    a.add_argument("--missing", default="drop", choices=["drop", "flag"])
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()
    say = (lambda *x: None) if o.quiet else print

    d = read_input(o.covariates, dtype={"worker_id": str})
    d = d[d["market"].isin([o.treated, o.control])].sort_values("worker_id").reset_index(drop=True)
    d["treat"] = (d["market"] == o.treated).astype(int)
    if d["treat"].nunique() < 2:
        raise SystemExit("one of the two markets has no worker in the covariates file")
    for c in LOGGED:
        d[c] = np.log1p(d[c])
    n0 = len(d)
    xs = list(COVS)
    if o.missing == "drop":
        d = d.dropna(subset=COVS).reset_index(drop=True)
    else:
        for c in COVS:
            if d[c].isna().any():
                d[c + "_missing"] = d[c].isna().astype(int)
                d[c] = d[c].fillna(d[c].mean())
                xs.append(c + "_missing")
        # flags that repeat each other (price and rating missing together) are kept once
        keep = []
        for c in xs:
            if np.linalg.matrix_rank(sm.add_constant(d[keep + [c]].values)) == len(keep) + 2:
                keep.append(c)
        xs = keep
    say(f"{n0} workers, {len(d)} with a score")

    X = sm.add_constant(d[xs].astype(float))
    fit = (sm.Logit if o.model == "logit" else sm.Probit)(d["treat"], X).fit(disp=0, maxiter=200)
    if not fit.mle_retvals["converged"]:
        raise SystemExit("the propensity model did not converge")
    d["pscore"] = fit.predict(X)

    s = d.groupby("treat")["pscore"].agg(["min", "max"])
    ok = pd.Series(True, index=d.index)
    if o.support == "treated":
        ok &= (d["treat"] == 0) | d["pscore"].between(s.loc[0, "min"], s.loc[0, "max"])
    T = d[ok & (d["treat"] == 1)].reset_index(drop=True)
    C = d[ok & (d["treat"] == 0)].reset_index(drop=True)
    k = nearest(T["pscore"].values, C["pscore"].values, o.caliper, o.replacement == "yes")
    if (k < 0).all():
        raise SystemExit("no pair within the caliper")
    T, C = T.assign(times_matched=(k >= 0).astype(int)), C.assign(times_matched=np.bincount(k[k >= 0], minlength=len(C)))
    m = pd.concat([T, C]).query("times_matched > 0")
    m[["worker_id", "treat", "pscore", "times_matched", "acc_fjobnum"]].to_csv(o.out, index=False)

    rows = compare(d, np.ones(len(d)), "before")
    rows += compare(m, np.ones(len(m)), "after, each worker once")
    rows += compare(m, m["times_matched"].values, "after, controls by times matched")
    pd.DataFrame(rows).to_csv(o.balance, index=False)
    say(f"off support {int((~ok).sum())}; pairs {int((k >= 0).sum())}; matched workers {len(m)} "
        f"({int(m['treat'].sum())} treated, {int((m['treat'] == 0).sum())} control)")


if __name__ == "__main__":
    main()
