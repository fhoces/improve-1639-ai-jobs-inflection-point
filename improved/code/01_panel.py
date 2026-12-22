"""From job histories to the worker-month panel (Tables 1 and 2) and the matching covariates (Table 3).

Page numbers are PDF pages of arXiv:2312.04180 version 3.
- Focal jobs: jobs of the worker's own market (p. 17). Jobs are dated by acceptance, not completion (p. 17).
- Workers with no job accepted before 1 November 2022 are dropped (p. 17).
- Months: May to October 2022 and January to October 2023 (p. 17). A month with no focal job stays, with zeros.

Usage: python3 01_panel.py --workers WORKERS.csv --jobs JOBS.csv --panel PANEL.csv --covariates COV.csv
       [--first 2022-05] [--last 2023-10] [--skip 2022-11,2022-12] [--active-before 2022-11-01]
       [--active any|focal] [--cov-before 2022-11-30]
"""
import argparse
import pandas as pd
from io_util import need, read_input

W_COLS = ["worker_id", "market", "registration_date", "country"]
J_COLS = ["job_id", "worker_id", "job_market", "accepted_date", "earnings", "hourly_rate", "rating"]


def month_number(d):
    return d.dt.year * 12 + d.dt.month


def load(workers, jobs):
    w = read_input(workers, dtype={"worker_id": str})
    j = read_input(jobs, dtype={"worker_id": str, "job_id": str})
    need(w, W_COLS, "workers file")
    need(j, J_COLS, "jobs file")
    w["registration_date"] = pd.to_datetime(w["registration_date"])
    j["accepted_date"] = pd.to_datetime(j["accepted_date"])
    if w["worker_id"].duplicated().any():
        raise SystemExit("workers file: a worker appears twice; give each worker one primary market")
    if j["job_id"].duplicated().any():
        raise SystemExit("jobs file: a job appears twice")
    if w[["market", "registration_date"]].isna().any().any():
        raise SystemExit("workers file: empty market or registration date")
    if j[["job_market", "accepted_date", "earnings"]].isna().any().any():
        raise SystemExit("jobs file: empty market, acceptance date or earnings")
    if not j["worker_id"].isin(w["worker_id"]).all():
        raise SystemExit("jobs file: jobs of workers who are not in the workers file")
    return w, j


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--workers", required=True)
    a.add_argument("--jobs", required=True)
    a.add_argument("--panel", required=True)
    a.add_argument("--covariates", required=True)
    a.add_argument("--first", default="2022-05")
    a.add_argument("--last", default="2023-10")
    a.add_argument("--skip", default="2022-11,2022-12")
    a.add_argument("--active-before", default="2022-11-01")
    a.add_argument("--active", default="any", choices=["any", "focal"])
    a.add_argument("--cov-before", default="2022-11-30", help="covariates use jobs accepted before this day")
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()
    say = (lambda *x: None) if o.quiet else print

    w, j = load(o.workers, o.jobs)
    j = j.merge(w[["worker_id", "market"]], on="worker_id")
    j["focal"] = j["job_market"] == j["market"]

    # Inactive workers out
    early = j[j["accepted_date"] < pd.Timestamp(o.active_before)]
    if o.active == "focal":
        early = early[early["focal"]]
    keep = w["worker_id"].isin(early["worker_id"])
    say("workers per market before and after the activity rule:")
    say(pd.DataFrame({"gathered": w.groupby("market").size(),
                      "active": w[keep].groupby("market").size()}).to_string())
    w = w[keep].reset_index(drop=True)
    f = j[j["focal"] & j["worker_id"].isin(w["worker_id"])].copy()

    # Worker-month panel
    skip = [s for s in o.skip.split(",") if s]
    months = [m for m in pd.period_range(o.first, o.last, freq="M").astype(str) if m not in skip]
    f["month"] = f["accepted_date"].dt.to_period("M").astype(str)
    g = f.groupby(["worker_id", "month"]).agg(
        fjobearn=("earnings", "sum"), fjobnum=("job_id", "size"), fjobprice=("earnings", "mean"),
        fhourprice=("hourly_rate", "mean"), fjobrating=("rating", "mean")).reset_index()
    p = w.merge(pd.DataFrame({"month": months}), how="cross").merge(g, on=["worker_id", "month"], how="left")
    p[["fjobearn", "fjobnum"]] = p[["fjobearn", "fjobnum"]].fillna(0)  # note to Table 2
    m = pd.PeriodIndex(p["month"], freq="M")
    p["tenure"] = (m.year * 12 + m.month - month_number(p["registration_date"])).clip(lower=0)
    assert len(p) == len(w) * len(months)
    p.drop(columns="registration_date").to_csv(o.panel, index=False)

    # Matching covariates, from the whole record before the release (p. 18)
    cut = pd.Timestamp(o.cov_before)
    b = f[f["accepted_date"] < cut].groupby("worker_id").agg(
        acc_fjobnum=("job_id", "size"), avg_fjobprice=("earnings", "mean"),
        avg_fhourprice=("hourly_rate", "mean"), avg_fjobrating=("rating", "mean")).reset_index()
    c = w.merge(b, on="worker_id", how="left")
    c["acc_fjobnum"] = c["acc_fjobnum"].fillna(0)
    c["acc_experience"] = (cut.year * 12 + cut.month - month_number(c["registration_date"])).clip(lower=0)
    c.to_csv(o.covariates, index=False)

    say(f"{len(w)} workers x {len(months)} months = {len(p)} rows")
    say(p.groupby("market")[["fjobearn", "fjobnum", "fjobprice", "fhourprice", "fjobrating", "tenure"]]
        .describe().stack(level=0, future_stack=True)[["count", "mean", "std", "min", "max"]].to_string())


if __name__ == "__main__":
    main()
