# Improvement report: Artificial Intelligence and Jobs: Has the Inflection Point Arrived?

| | |
|---|---|
| Study | Artificial Intelligence and Jobs: Has the Inflection Point Arrived? Evidence from an Online Labor Platform |
| Authors | Dandan Qiao, Huaxia Rui and Qian Xiong, 2026 (first posted in 2023) |
| Version used | arXiv version 3 of 12 December 2025, https://arxiv.org/abs/2312.04180v3. Published in the Journal of Management Information Systems 43(1), 5-37, https://doi.org/10.1080/07421222.2025.2602400 (the published text was not compared) |
| Census score before | 3 of 7: method described; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the authors' data; mark "our code" |
| Date | 21 December 2026 (searches, code, checks); 22 December 2026 (second check) |
| Done by | Claude Opus 5.6 (searches, plan, code and checks) and a second Claude Opus 5.6 agent (second check), under the census project's improvement protocol |
| Cost | 4.16 dollars at API list prices: 2.39 for the searches, plan, code and checks of 21 December and 1.77 for the second check of 22 December |

## 1. Summary
The paper compares freelancers in translation with similar freelancers in construction design, before and after the
release of ChatGPT. It finds 9.0 percent fewer jobs and 29.7 percent lower earnings (Table 4: -0.094 and -0.353 in logs).
The authors published no code and no data. This work adds Python code from the job records to Table 4, which moves
the study from 3 to 4 of 7: code now exists, though it cannot be run without the authors' records.

## 2. What the authors published
The paper and one set of slides. Places searched on 21 December 2026:

- The journal's page (jmis-web.org): the abstract only.
- The publisher's page (tandfonline.com): refused the script, then opened in a browser on 21 December 2026. It says
  nothing on data or code. Its one supplement is a Word file of 357 KB, the online appendices. The download was refused,
  so the appendices were not read. They may describe the method further, such as the list of specialties (Table A-1).
- The repository of the National University of Singapore: two records, each with the accepted manuscript only, behind a
  sign-in. Not opened.
- The pages of Dandan Qiao and Huaxia Rui: the paper, and slides of 10 January 2025
  (https://huaxia.ai/slides/inflection.pdf). No code or data. No page of Qian Xiong was found.
- GitHub, OSF, Harvard Dataverse, Zenodo, figshare and DataCite: nothing for this paper.
- arXiv versions 1 and 2: no code or data.
- openICPSR: not searched. The site answered with an error.
- SSRN: not opened, under the project's rules.

## 3. What was improved
- `code/01_panel.py` turns job histories into a table of workers by month: focal jobs, earnings, prices, ratings, tenure.
  It drops inactive workers and leaves out November and December 2022, as the paper does.
- `code/02_match.py` matches each treated worker to the nearest comparison worker by propensity score, with the paper's
  limits on distance, and writes the balance table (Tables 3 and 5).
- `code/03_did.py` estimates the effects of Tables 4 and 6, the monthly effects of Table 7, and the splits by US
  location and experience of Tables 13 and 14.
- `code/04_printed_checks.py` tests the printed numbers against each other.
- `out/layout.md` states the input files the code expects.

## 4. How it was checked
The checks were run by the agent that wrote the code. A second agent ran them again on 22 December 2026, with
identical output, and read the paper against the code.

- **Main output (Table 4, -0.094 and -0.353): not run.** The records are not public.
- **Execution test on made-up files: passed, 39 of 39 checks.** The panel equals a second calculation job by job. The
  coefficient, its standard error and the adjusted R-squared equal those of a standard statistics library. A planted
  effect falls inside its 95 percent interval. No estimate from the made-up files is kept.
- **Sizes, by arithmetic: agree.** 36,416 observations are 2,276 workers times 16 months, and 50,224 are 3,139 times 16.
- **Table 7 against Tables 4 and 6: agrees.** With the paper's fixed effects, the overall effect is the mean of the
  monthly effects after the release minus the mean before, when tenure adds nothing of its own.

| Effect on | From Table 7 | Printed |
|---|---|---|
| Translation, log jobs (Table 4) | -0.0942 | -0.094 |
| Translation, log earnings (Table 4) | -0.3530 | -0.353 |
| Web development, log jobs (Table 6) | 0.0617 | 0.062 |
| Web development, log earnings (Table 6) | 0.5093 | 0.510 |

  This check uses only numbers the authors printed. It supports our reading of the equation. It does not reproduce
  Table 4.
- **Matching, written a second time: passed.** On made-up files, separate code by the second agent chose the same treated
  workers and the same comparison workers, each used the same number of times.
- **Errors planted in the code: 10 of 10 detected.** The second agent changed one line at a time in a copy: the logarithm,
  the reuse of comparison workers, the months of the panel, the date of the covariates. Each time the execution test
  failed or stopped.
- **Evidence on the unstated choices**, from the printed tables only, is in part 4 of `out/checks.txt`. The second agent
  added it. No other script changed, and no number of the first run moved.

## 5. What it does not do
- It does not reproduce any table of the paper. The scripts were run on made-up files only.
- It does not cover the eleven other markets, the step from ChatGPT 3.5 to 4.0, total demand (Tables 9 to 12), the
  robustness checks or the economic model.
- The percentages of the paper (9.0 and 29.7) read the coefficients as changes in logs. With log(1 + x) and about four
  in five months without a job (Table 2), a coefficient is not exactly a percentage, and the one on earnings depends on
  the currency unit. This is a limit of the published reading, if the authors used log(1 + x).
- The effect is for one platform that serves more than 180 countries (page 13), not for the United States.

## 6. Choices the paper does not state
All 23 are in `out/choices.tsv`, with the place in the paper and the reason. The ones that matter most:

- Logarithm: log(1 + x). Months with no job are in the sample, so a plain logarithm is not possible. Nothing in the paper
  tells log(1 + x) from the inverse hyperbolic sine or another added constant. Switch: `--log`.
- Matching: a comparison worker can be used more than once. The matched workers of Table 6 (3,139) and of Table 8
  (1,719, by division) are odd numbers, which distinct pairs cannot give. The p-values of Tables 3 and 5 also fit more
  observations than there are distinct workers. The paper does not say it in words. Switch: `--replacement`.
- Propensity model: logit. Switch: `--model probit`.
- Workers with no hourly job or no rating before the release: left out of the matching.
  Table 3 fits this: its workers before matching are more experienced than all active workers can be on average.
  Switch: `--missing flag`.
- Each matched worker counts once in the regression. When comparison workers are reused, counting them once per match
  can give another result. Switch: `--weights matches`.
- Months: May to October 2022 and January to October 2023. The paper states this (page 17), and 16 months per worker
  confirm it. Matching uses jobs up to 29 November 2022, the day before the release, so it does count November jobs.
  Switch: `--cov-before`.
- Which jobs belong to a market: read from the records. The paper does not describe the rule.

## 7. How to get the data
The authors hold the worker profiles and job histories. The paper does not name the platform and says nothing about
access. Nothing was obtained, and no public file with the job histories of named markets is known to us.

Whoever runs the code on the records can compare with Table 4. The main output matches if both coefficients are within 4
percent of -0.094 and -0.353, with 2,276 matched workers.

## 8. How to run it
Python 3 with pandas, numpy, scipy and statsmodels. Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4, scipy 1.13.1
and statsmodels 0.14.6.

From the folder `improved/`:

```
python3 code/04_printed_checks.py out/checks.txt
python3 test/run_test.py
python3 code/01_panel.py --workers WORKERS.csv --jobs JOBS.csv --panel panel.csv --covariates cov.csv
python3 code/02_match.py --covariates cov.csv --treated translation --caliper 0.0002 --out matched.csv --balance table3.csv
python3 code/03_did.py --panel panel.csv --matched matched.csv --out table4.csv
```

The first two need nothing. The last three need the platform records.

## 9. Files
- `README.md`, `.gitignore` and this report at the top.
- `improved/` (the files of this work): `README.md`; `code/`, the four scripts and a helper; `out/`, the checks, the
  choices and the input layout; `test/`, the execution test and its result.
