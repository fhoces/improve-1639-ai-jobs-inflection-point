# Improvement of "Artificial Intelligence and Jobs: Has the Inflection Point Arrived? Evidence from an Online Labor Platform" (Qiao, Rui and Xiong)

Journal of Management Information Systems 43(1), 2026 (first posted as arXiv:2312.04180 in 2023).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the steps behind Table 4 (panel, matching, difference-in-differences), with arithmetic checks on the printed numbers and a
test on made-up files. The code was not run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no
input data.

## Where to get the original materials

- **The paper, published version**: https://doi.org/10.1080/07421222.2025.2602400 (Journal of Management Information Systems 43(1), 2026).
  The report used arXiv version 3 of 12 December 2025, https://arxiv.org/abs/2312.04180v3, and did not compare it with the published text.
  An open copy of the second author's slides is at https://huaxia.ai/slides/inflection.pdf.
- **Supplement**: the publisher's page lists one supplement, a Word file with the online appendices (it includes the list of specialties, Table A-1).
  It was not read for this work.
- **Code and data of the authors**: none published. Section 2 of the report lists the places searched.
- **The platform's records** (worker profiles and job histories): held by the authors, not public. The paper does not name the platform.
  `improved/out/layout.md` says which files and columns the code expects.

## Running

Python 3 with pandas, numpy, scipy and statsmodels. From `improved/`:

    python3 code/04_printed_checks.py out/checks.txt   # arithmetic on printed numbers, needs no data
    python3 test/run_test.py                           # makes made-up files in a temporary folder, deletes them

The steps that need the platform records are in `improved/README.md`.
