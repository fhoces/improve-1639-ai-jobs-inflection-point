# Code for "Artificial Intelligence and Jobs: Has the Inflection Point Arrived?"

Code written on 2026-12-21 from the paper (arXiv:2312.04180 version 3) by an Opus 5.6 agent of the AI-economy census.
The authors published no code and no data. The code cannot reproduce the paper here: it needs the worker records the
authors gathered from a freelance platform. See [`../IMPROVEMENT-REPORT.md`](../IMPROVEMENT-REPORT.md).

## Scripts (code/)

- `01_panel.py`: from workers and jobs to the worker-month panel (Tables 1 and 2) and the matching covariates.
- `02_match.py`: propensity score, common support, 1:1 nearest neighbor, balance table (Tables 3 and 5).
- `03_did.py`: difference-in-differences (Tables 4 and 6), monthly model (Table 7), interactions (Tables 13 and 14).
- `04_printed_checks.py`: arithmetic on numbers printed in the paper. Needs no data. Writes `out/checks.txt`.
- `io_util.py`: reads a CSV and skips the first line of the made-up test files.

## How to run

    python3 code/04_printed_checks.py out/checks.txt
    python3 test/run_test.py

With the platform records, in the layout of `out/layout.md`:

    python3 code/01_panel.py --workers WORKERS.csv --jobs JOBS.csv --panel panel.csv --covariates cov.csv
    python3 code/02_match.py --covariates cov.csv --treated translation --caliper 0.0002 --out m_tl.csv --balance table3.csv
    python3 code/03_did.py --panel panel.csv --matched m_tl.csv --out table4.csv
    python3 code/03_did.py --panel panel.csv --matched m_tl.csv --out table7_tl.csv --model event
    python3 code/02_match.py --covariates cov.csv --treated web --caliper 0.000046 --out m_wd.csv --balance table5.csv
    python3 code/03_did.py --panel panel.csv --matched m_wd.csv --out table6.csv

Tables 13 and 14: add `--by us` or `--by experienced` to `03_did.py`. For the longer window of
Table 8, `--last 2025-01` in `01_panel.py`; the table has fewer workers than Tables 4 and 6 and the paper does not say why.

Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4, scipy 1.13.1, statsmodels 0.14.6.

## Switches

- 01: `--first`, `--last`, `--skip`, `--active-before`, `--active any|focal`, `--cov-before`.
- 02: `--caliper`, `--model logit|probit`, `--replacement yes|no`, `--support treated|none`, `--missing drop|flag`.
- 03: `--model static|event`, `--by none|us|experienced`, `--log log1p|ihs`, `--weights none|matches`,
  `--correction reghdfe|none`, `--after`, `--us`.

Every choice the paper does not settle is in `out/choices.tsv`.

## Data

Held by the authors (Dandan Qiao, Huaxia Rui, Qian Xiong). The paper does not name the platform and says nothing on
access. No data are in this folder.

## Test

`test/run_test.py` makes tiny made-up files in a temporary folder, runs the scripts, writes only "passed" or "failed" to
`test/RESULT.txt`, and deletes the files. No number from them is a result.
