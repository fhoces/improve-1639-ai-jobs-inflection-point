"""Read a CSV; a first line starting with "MADE UP" (the mark of the test files) is skipped."""
import pandas as pd


def read_input(path, **kw):
    with open(path) as f:
        first = f.readline()
    return pd.read_csv(path, skiprows=1 if first.startswith("MADE UP") else 0, **kw)


def need(df, cols, name):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise SystemExit(f"{name}: columns missing: {missing}")
