"""Arithmetic on numbers printed in the paper (arXiv:2312.04180 version 3). No data are used.

1. Observations divided by workers (Tables 2, 4, 6, 8).
2. The percentages of the text against the coefficients.
3. Table 7 against Tables 4 and 6. In a balanced panel with worker and month effects, the static coefficient is the
   mean of the coefficients after the release minus the mean of those before, the baseline month counting as 0
   (exact when tenure is absorbed). It tests how Equation (1) is read. It is not a reproduction of Table 4.
4. What Tables 2, 3, 5 and 8 say on months with no job, on the reuse of controls and on workers with a missing covariate.

Usage: python3 04_printed_checks.py OUT.txt
"""
import math
import sys
from statistics import NormalDist

T7 = {  # Table 7 (pp. 41 and 42): months -6 to -2, then 0 to +9; last, the coefficient of Table 4 or 6
    "Translation, log(Fjobnum), Table 4": ([-.036, .005, -.011, .013, .005],
        [-.077, -.079, -.067, -.110, -.096, -.095, -.096, -.105, -.134, -.123], -.094),
    "Translation, log(Fjobearn), Table 4": ([-.155, .250, .069, .089, .165],
        [-.251, -.196, -.170, -.352, -.255, -.301, -.276, -.364, -.372, -.296], -.353),
    "Web development, log(Fjobnum), Table 6": ([-.012, -.021, .001, .027, .013],
        [.070, .055, .066, .044, .060, .047, .068, .062, .074, .084], .062),
    "Web development, log(Fjobearn), Table 6": ([-.098, -.117, -.046, .143, .102],
        [.554, .432, .504, .401, .540, .336, .566, .559, .632, .542], .510)}
v = lambda ok: "agrees" if ok else "DOES NOT AGREE"

L = ["Checks by arithmetic on printed numbers. The main output (Table 4) was not run: the records are not public.", "",
     "1. Counts"]
for name, obs, n in [("Table 4", 36416, 2276), ("Table 6", 50224, 3139)]:
    L.append(f"{name}: {obs} observations / {n} workers = {obs / n:g} months (paper, p. 17: 6 + 10 = 16): {v(obs == 16 * n)}")
for name, obs, got in [("construction design", 86688, 6293), ("translation", 91744, 7181), ("web development", 172448, 13230)]:
    L.append(f"Table 2, {name}: {obs} / 16 = {obs / 16:g} workers, of {got} gathered (p. 17): "
             f"{v(obs % 16 == 0 and obs / 16 <= got)}")
for name, obs in [("translation", 53289), ("web development", 66092)]:
    L.append(f"Table 8, {name}: {obs} / 31 months (May 2022 to January 2025 without November and December 2022) "
             f"= {obs / 31:g} workers: {v(obs % 31 == 0)}")
L += ["Months without a job are therefore in the sample, so the logarithm must accept zero.",
      "3139 is odd, so the matched sample is not made of distinct pairs. The likely reading is that controls are reused.", "",
      "2. Percentages of the text (pp. 19 and 20)"]
for b, txt in [(-.094, -9.0), (-.353, -29.7), (.062, 6.4), (.510, 66.5)]:
    x = 100 * (math.exp(b) - 1)
    L.append(f"exp({b}) - 1 = {x:.1f} percent, printed {txt}: {v(round(x, 1) == txt)}")
L += ["", "3. Mean of Table 7 after the release minus mean before, against the static coefficient"]
for k, (pre, post, b) in T7.items():
    d = sum(post) / 10 - sum(pre) / 6
    bound = .0005 * (1 + 5 / 6 + 1)  # each printed number is rounded to three decimals
    L.append(f"{k}: {d:.4f}, printed {b:.3f}: {v(abs(d - b) <= bound)} (rounding allows {bound:.4f})")
L += ["", "4. Evidence on choices the paper does not state"]
for name, jobs, obs in [("construction design", 14312, 86688), ("translation", 17449, 91744), ("web development", 35398, 172448)]:
    L.append(f"Table 2, {name}: {jobs} of {obs} worker-months have a job price, so {100 * (1 - jobs / obs):.0f} percent have no focal job")
L.append("Matched workers: 2276 (Table 4), 3139 (Table 6), 1719 and 2132 (Table 8, by the division above). Two of the four are odd.")
# Balance tests after matching: p-value and standardized difference. t = d x root(n1 n2 / (n1 + n2)) when both use the
# same spread; n1 n2 / (n1 + n2) cannot pass N / 4 when N workers count once each.
T35 = {"Table 3": (2276, [(.504, .022), (.174, .044), (.787, .009), (.312, .033), (.116, .045)]),
       "Table 5": (3139, [(.747, .009), (.575, .015), (.632, .010), (.554, .016), (.284, .028)])}
for name, (n, rows) in T35.items():
    low = [(NormalDist().inv_cdf(1 - (p + .0005) / 2) / (d + .0005)) ** 2 for p, d in rows]  # least value rounding allows
    L.append(f"{name}: the five p-values need n1 n2 / (n1 + n2) of at least {min(low):.0f}; {n} workers counted once give at most "
             f"{n / 4:.0f}: {'more observations than workers' if min(low) > n / 4 else 'no conclusion'}")
L.append("This fits controls counted once per match. It would also fit a spread after matching at least "
         f"{100 * (1 - max(math.sqrt(n / 4 / (NormalDist().inv_cdf(1 - (p + .0005) / 2) / (d + .0005)) ** 2) for n, rows in T35.values() for p, d in rows)):.0f} "
         "percent smaller than before, for every covariate, with differences divided by the spread before.")
top = math.log1p(38.929 - (sum(range(-6, 0)) + sum(range(2, 12))) / 16)  # mean tenure of Table 2 moved to November 2022
L.append(f"Translation workers: the mean tenure of Table 2 allows a mean log(1 + experience), counted to November 2022, of at most {top:.3f} for all active workers. "
         "Table 3 prints 3.628 before matching: " + ("the matching started from a part of them" if top < 3.6275 else "no conclusion"))
text = "\n".join(L) + "\n"
open(sys.argv[1], "w").write(text)
print(text)
