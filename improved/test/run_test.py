"""Execution test on tiny made-up files. Writes only "passed" or "failed" to test/RESULT.txt.
The made-up files live in a temporary folder that is deleted; no estimate from them is printed or kept.
Usage: python3 test/run_test.py
"""
import os
import subprocess
import sys
import tempfile
import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")
MARK = "MADE UP, FOR EXECUTION ONLY\n"
RES = []


def check(name, ok):
    RES.append(f"{name}: {'passed' if ok else 'failed'}")


def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(CODE, script), *map(str, args), "--quiet"], capture_output=True, text=True)
    return r.returncode == 0, r.stderr


def save(df, path):
    with open(path, "w") as f:
        f.write(MARK)
        df.to_csv(f, index=False)


def made_up(rng, n=260):
    W, J = [], []
    for k, market in enumerate(["construction", "translation"]):
        for i in range(n):
            wid = f"{market[0]}{i:04d}"
            reg = pd.Timestamp("2016-01-01") + pd.Timedelta(days=int(rng.integers(0, 2480)))
            W.append((wid, market, reg.date(), "United States" if rng.random() < .3 else "Other"))
            quality, price = rng.normal(), rng.normal(5 + .1 * k, .6)
            for _ in range(int(rng.integers(0, 40))):
                d = reg + pd.Timedelta(days=int(rng.integers(0, (pd.Timestamp("2023-12-31") - reg).days)))
                focal = rng.random() < .7
                hourly = rng.random() < .5
                J.append((wid, market if focal else "other", d.date(), round(float(np.exp(price + rng.normal(0, .5))), 2),
                          round(float(np.exp(3 + .2 * quality + rng.normal(0, .3))), 2) if hourly else np.nan,
                          round(float(np.clip(4.8 + .1 * quality + rng.normal(0, .2), 1, 5)), 2) if rng.random() < .8 else np.nan))
    w = pd.DataFrame(W, columns=["worker_id", "market", "registration_date", "country"])
    j = pd.DataFrame(J, columns=["worker_id", "job_market", "accepted_date", "earnings", "hourly_rate", "rating"])
    j.insert(0, "job_id", [f"j{i}" for i in range(len(j))])
    return w, j


def reference_panel(w, j):
    """The panel again, by loops over single jobs, written apart from 01_panel.py."""
    months = [(2022, m) for m in range(5, 11)] + [(2023, m) for m in range(1, 11)]
    out = {}
    for r in w.itertuples():
        mine = [x for x in j.itertuples() if x.worker_id == r.worker_id]
        if not any(str(x.accepted_date) < "2022-11-01" for x in mine):
            continue
        for y, m in months:
            sel = [x for x in mine if x.job_market == r.market and str(x.accepted_date)[:7] == f"{y}-{m:02d}"]
            ten = max(0, (y - r.registration_date.year) * 12 + m - r.registration_date.month)
            out[(r.worker_id, f"{y}-{m:02d}")] = (len(sel), sum(x.earnings for x in sel), ten)
    return out


def dummy_ols(y, X, worker, month, w=None):
    D = pd.concat([X.reset_index(drop=True), pd.get_dummies(pd.Series(worker), dtype=float, prefix="w"),
                   pd.get_dummies(pd.Series(month), dtype=float, prefix="m", drop_first=True)], axis=1)
    g = pd.factorize(worker)[0]
    return sm.WLS(y, D, weights=np.ones(len(y)) if w is None else w).fit(
        cov_type="cluster", cov_kwds={"groups": g, "use_correction": False})


def main():
    rng = np.random.default_rng(1639)
    with tempfile.TemporaryDirectory() as t:
        P = lambda f: os.path.join(t, f)
        w, j = made_up(rng)
        save(w, P("w.csv")); save(j, P("j.csv"))
        base = ["--workers", P("w.csv"), "--jobs", P("j.csv")]
        ok, _ = run("01_panel.py", *base, "--panel", P("p.csv"), "--covariates", P("c.csv"))
        check("01_panel.py finishes", ok)
        p = pd.read_csv(P("p.csv"), dtype={"month": str})
        ref = reference_panel(w, j)
        same = len(ref) == len(p) and all(
            (a := ref.get((r.worker_id, r.month))) and a[0] == r.fjobnum and abs(a[1] - r.fjobearn) < 1e-6 and a[2] == r.tenure
            for r in p.itertuples())
        check("panel equals a second calculation job by job (workers kept, focal jobs, earnings, tenure)", same)
        check("16 months per worker, November and December 2022 absent",
              (p.groupby("worker_id").size() == 16).all() and not p["month"].isin(["2022-11", "2022-12"]).any())
        c = pd.read_csv(P("c.csv"))
        x = c[c["acc_fjobnum"] > 0].iloc[3]
        mine = j[(j.worker_id == x.worker_id) & (j.job_market == x.market) & (j.accepted_date.astype(str) < "2022-11-30")]
        check("matching covariates of one worker equal a hand calculation", len(mine) == x.acc_fjobnum
              and np.isclose(mine.earnings.mean(), x.avg_fjobprice) and np.isclose(mine.hourly_rate.mean(), x.avg_fhourprice, equal_nan=True))

        M = ["--covariates", P("c.csv"), "--treated", "translation", "--caliper", ".02"]
        ok, _ = run("02_match.py", *M, "--out", P("m.csv"), "--balance", P("b.csv"))
        check("02_match.py finishes", ok)
        m = pd.read_csv(P("m.csv"))
        T, C = m[m.treat == 1], m[m.treat == 0]
        check("every matched treated worker has a matched control within the caliper",
              all(np.abs(C.pscore - s).min() <= .02 for s in T.pscore))
        check("control uses add up to the number of pairs", C.times_matched.sum() == len(T))
        check("matched treated scores lie on the common support",
              T.pscore.between(C.pscore.min() - .02, C.pscore.max() + .02).all())
        b = pd.read_csv(P("b.csv")).set_index(["sample", "variable"])
        d = c.dropna(subset=["avg_fjobprice", "avg_fhourprice", "avg_fjobrating"])
        from scipy import stats
        a1, a0 = [np.log1p(d.loc[d.market == k, "avg_fjobprice"]) for k in ("translation", "construction")]
        check("balance table: p-value equals a standard t test",
              np.isclose(b.loc[("before", "avg_fjobprice"), "p_value"], stats.ttest_ind(a1, a0).pvalue))
        run("02_match.py", *M, "--replacement", "no", "--out", P("m1.csv"), "--balance", P("b1.csv"))
        m1 = pd.read_csv(P("m1.csv"))
        check("without replacement: as many controls as treated, each used once",
              (m1.treat == 1).sum() == (m1.treat == 0).sum() and (m1.times_matched == 1).all())

        D = ["--panel", P("p.csv"), "--matched", P("m.csv")]
        ok, _ = run("03_did.py", *D, "--out", P("r.csv"))
        check("03_did.py static model finishes", ok)
        r = pd.read_csv(P("r.csv"))
        q = p.merge(m, on="worker_id")
        post = (q.month >= "2023-01").astype(float)
        X = pd.DataFrame({"ChatGPT": q.treat * post, "tenure": q.tenure.astype(float)})
        o = dummy_ols(np.log1p(q.fjobearn).values, X, q.worker_id.values, q.month.values)
        G, N, K = q.worker_id.nunique(), len(q), 2 + 16
        z = r[(r.outcome == "log(Fjobearn)") & (r.term == "ChatGPT")].iloc[0]
        check("coefficient equals a regression with worker and month dummies", np.isclose(z.coef, o.params["ChatGPT"], atol=1e-8))
        check("clustered standard error equals it after the small-sample factor",
              np.isclose(z.se, o.bse["ChatGPT"] * np.sqrt(G / (G - 1) * (N - 1) / (N - K)), rtol=1e-6))
        check("adjusted R-squared equals it", np.isclose(z.adj_r2, o.rsquared_adj, atol=1e-8))
        check("observations are workers times 16", z.observations == z.workers * 16 and z.workers == len(m))
        run("03_did.py", *D, "--out", P("rw.csv"), "--weights", "matches")
        rw = pd.read_csv(P("rw.csv")); ow = dummy_ols(np.log1p(q.fjobearn).values, X, q.worker_id.values, q.month.values, q.times_matched.values)
        check("weighted version equals weighted dummy regression", np.isclose(
            rw[(rw.outcome == "log(Fjobearn)") & (rw.term == "ChatGPT")].coef.iloc[0], ow.params["ChatGPT"], atol=1e-8))

        ok, _ = run("03_did.py", *D, "--out", P("e.csv"), "--model", "event")
        e = pd.read_csv(P("e.csv")); e1 = e[(e.outcome == "log(Fjobearn)") & e.term.str.startswith("RelTime")]
        check("event model: 15 monthly coefficients, -6 to -2 and 0 to +9",
              ok and list(e1.term) == [f"RelTime{k:+d}" for k in [*range(-6, -1), *range(0, 10)]])
        for by in ("us", "experienced"):
            ok, _ = run("03_did.py", *D, "--out", P("h.csv"), "--by", by)
            h = pd.read_csv(P("h.csv"))
            check(f"interaction model by {by}: the three terms of the paper's table",
                  ok and {f"{by} x ChatGPT", "ChatGPT", f"{by} x After"} <= set(h.term))

        # Planted effect, on a panel whose outcomes are built from the equation
        n = 400; ids = [f"x{i:03d}" for i in range(n)]; months = sorted(p.month.unique())
        s = pd.DataFrame([(i, mo) for i in ids for mo in months], columns=["worker_id", "month"])
        num = s.worker_id.str[1:].astype(int); s["treat"] = (num < n // 2).astype(int)
        y = 4 + rng.normal(size=n)[num] + .02 * num / n + .1 * s.month.map({x: k for k, x in enumerate(months)}) \
            - .3 * s.treat * (s.month >= "2023-01") + rng.normal(0, .5, len(s))
        s["fjobnum"] = s["fjobearn"] = np.expm1(y); s["country"] = "Other"; s["tenure"] = 20 + s.month.map({x: k for k, x in enumerate(pd.period_range("2022-05", "2023-10", freq="M").astype(str))})
        mm = s.drop_duplicates("worker_id")[["worker_id", "treat"]].assign(pscore=.5, times_matched=1, acc_fjobnum=1)
        save(s.drop(columns="treat"), P("sp.csv")); save(mm, P("sm.csv"))
        S = ["--panel", P("sp.csv"), "--matched", P("sm.csv")]
        ok, _ = run("03_did.py", *S, "--out", P("s.csv")); k = pd.read_csv(P("s.csv")).query("term == 'ChatGPT'").iloc[0]
        check("planted effect inside the 95 percent interval", abs(k.coef + .3) < 1.96 * k.se)
        check("tenure is dropped when the fixed effects absorb it", "tenure" not in set(pd.read_csv(P("s.csv")).term))
        run("03_did.py", *S, "--out", P("se.csv"), "--model", "event")
        v = pd.read_csv(P("se.csv")).query("outcome == 'log(Fjobnum)'").set_index("term").coef
        pre, aft = v[[f"RelTime{k:+d}" for k in range(-6, -1)]].sum() / 6, v[[f"RelTime{k:+d}" for k in range(10)]].mean()
        check("mean after minus mean before of the monthly coefficients equals the static one", np.isclose(aft - pre, k.coef, atol=1e-8))

        # Every switch does something
        def differs(script, args, outs, sw):
            files = [P("sw" + x) for x in outs]
            flags = [y for f, x in zip(files, outs) for y in ("--" + x, f)]
            ok1, _ = run(script, *args, *flags); a_ = [open(f).read() for f in files]
            ok2, _ = run(script, *args, *flags, *sw); return ok1 and ok2 and a_ != [open(f).read() for f in files]
        for sw in (["--active", "focal"], ["--active-before", "2022-05-01"], ["--cov-before", "2022-11-01"], ["--last", "2023-12"], ["--first", "2022-07"], ["--skip", ""]):
            check("01 switch " + " ".join(sw), differs("01_panel.py", base, ["panel", "covariates"], sw))
        for sw in (["--model", "probit"], ["--replacement", "no"], ["--missing", "flag"], ["--caliper", ".0005"]):
            check("02 switch " + " ".join(sw), differs("02_match.py", M, ["out", "balance"], sw))
        for sw in (["--log", "ihs"], ["--weights", "matches"], ["--correction", "none"], ["--after", "2023-03"]):
            check("03 switch " + " ".join(sw), differs("03_did.py", D, ["out"], sw))
        # Common support: a treated worker far outside the control scores, with a caliper that would accept anyone
        far = pd.read_csv(P("c.csv")); far.loc[far.market == "translation", "avg_fjobprice"] *= 3
        save(far, P("far.csv")); FM = ["--covariates", P("far.csv"), "--treated", "translation", "--caliper", "1", "--balance", P("fb.csv")]
        size = {}
        for su in ("none", "treated"):
            run("02_match.py", *FM, "--support", su, "--out", P("fm.csv")); size[su] = (pd.read_csv(P("fm.csv")).treat == 1).sum()
        check("common support drops treated workers outside the control scores", size["treated"] < size["none"])

        # Stops
        save(pd.concat([w, w.iloc[:1]]), P("w2.csv"))
        ok, err = run("01_panel.py", "--workers", P("w2.csv"), "--jobs", P("j.csv"), "--panel", P("x"), "--covariates", P("y"))
        check("01 stops when a worker appears twice", not ok and "twice" in err)
        ok, err = run("03_did.py", *D, "--out", P("z.csv"), "--by", "us", "--us", "Nowhere")
        check("03 stops when no worker has the country asked for", not ok and "Nowhere" in err)

    with open(os.path.join(HERE, "RESULT.txt"), "w") as f:
        f.write("Execution test on made-up files. Only passed or failed is recorded.\n" + "\n".join(RES) + "\n")
    print("\n".join(RES)); print(sum(x.endswith("passed") for x in RES), "of", len(RES), "passed")


if __name__ == "__main__":
    main()
