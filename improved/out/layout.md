# Input files the code expects

The records were gathered by the authors from a freelance platform the paper does not name. They are not public.
Column names are ours. Pages are PDF pages of arXiv:2312.04180 version 3.

## workers.csv (one row per worker)

| column | type | meaning |
|---|---|---|
| worker_id | text | the worker |
| market | text | the worker's primary market: `construction`, `translation` or `web` (p. 17) |
| registration_date | YYYY-MM-DD | registration on the platform (tenure, Table 1) |
| country | text | country of residence (used for Table 13 only) |

## jobs.csv (one row per job accepted, whole work history)

| column | type | meaning |
|---|---|---|
| job_id | text | the job |
| worker_id | text | as in workers.csv |
| job_market | text | the market the job belongs to; the job is focal when it equals the worker's market (p. 17). The paper does not say how a job is assigned to a market |
| accepted_date | YYYY-MM-DD | acceptance of the job (the platform shows job start dates, p. 14) |
| earnings | number | total paid for the job, fixed-price or hourly |
| hourly_rate | number or empty | hourly rate; empty for a fixed-price job |
| rating | 1 to 5 or empty | rating of the job |

Markets are sets of the platform's "specialties". The full list is in the paper's Online Appendix A, not found. The
second author's slides of 10 January 2025 (https://huaxia.ai/slides/inflection.pdf, slide 8) name them for two markets:
five for translation (language localization; general, technical document, legal document and medical document
translation) and three for web development (back-end, front-end and full stack development).

## Counts to expect with the authors' records

| step | construction | translation | web development | page |
|---|---|---|---|---|
| workers gathered | 6,293 | 7,181 | 13,230 | 17 |
| rows of the panel (Table 2) | 86,688 | 91,744 | 172,448 | 40 |
| the same divided by 16 months | 5,418 | 5,734 | 10,778 | our arithmetic |
| workers after matching | | 2,276 | 3,139 | 41 |
