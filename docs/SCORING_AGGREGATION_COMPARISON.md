# Comparison of scoring policies

Step 8.8A. Tool: `python -m evaluation.tools.run_scoring_policies`; results:
`evaluation/benchmarks/scoring_math_v1/step88a-first/`. Criteria, decisions and weights are identical on both sides, so every
difference comes from the formula, from availability or from the new `partly_read_statement` rule. **All inputs are synthetic and
known. There are no human scores, so this shows which policy behaves consistently, not which one is more accurate.**

## The alternatives

| | A: evaluated only (2.7.0) | B: fixed applicable denominator | **C: documented minimum (3.0.0)** | D: complete scores only |
|---|---|---|---|---|
| Value | credit / evaluated weight | proven credit / applicable weight | as B, named a minimum, with bounds; none if the list is incomplete | only if nothing is open |
| Failure becomes unknown | **rises** | unchanged | unchanged | disappears |
| Open criterion | ignored | looks like a failure | "at least", upper bound shows the rest | no information |
| Unread requirement | ignored | ignored, so the "fixed" weight is wrong | no value | no value |
| Can be misread as | a finished good score | a finished bad score | a low score, if the interface hides the meaning | nothing |

C was chosen. A rewards missing knowledge. B has the right number but not its meaning, and is wrong for incomplete lists. D is the
safest, but would leave almost nothing: 5 of 225 labelled pairs, and no Word file at all.

Also considered: showing the known part as the value of an incomplete list (rejected, it shows 100 for a list that was half read), and a
middle value between the bounds (rejected, nothing supports the assumption that half of the open criteria are met).

## Availability

Inputs that get a value:

| Set | Inputs | A = B | C | D |
|---|---|---|---|---|
| Hand-made criteria | 40 | 33 | 30 | 15 |
| matching_v1, labelled decisions | 225 | 205 | 205 | 5 |
| matching_v1, engine | 225 | 209 | 209 | 0 |
| Job descriptions in free wording (extraction_v2, reliability_v2) | 76 | 66 | **34** | 10 |
| Compatibility files | 213 | 201 | 192 | 107 |

The free-wording row is the price: 32 of 66 numbers disappear, because the engine itself reports words or statements it did not
understand. Each of those numbers was calculated from an incomplete list. Better reading is the only good way to win them back.

## Old and new values

| Set | Mean old → new | Mean drop | Largest drop | Values that fell by more than 10 | Values that rose |
|---|---|---|---|---|---|
| Hand-made criteria | 80.2 → 67.5 | 12.6 | 50.0 | 13 of 30 | 0 |
| matching_v1, labelled | 37.8 → 29.2 | 8.6 | 32.3 | 70 of 205 | 0 |
| matching_v1, engine | 31.2 → 21.9 | 9.3 | 33.8 | 79 of 209 | 0 |
| Free wording | 1.8 → 1.8 | 0.3 | 8.3 | 0 of 34 | 0 |
| Compatibility | 98.0 → 90.1 | 8.5 | 40.0 | 73 of 192 | 0 |

The means are over the values available on each side; the drops are over inputs with both. Values fall because open criteria no longer
count as if they did not exist. That is not a target: complete scores are identical in all sets. The free-wording
pairs join unrelated CVs and job descriptions, so their values are near 0 and show availability only.
Coverage is unchanged except in 15 free-wording pairs, where the new rule opens 17 requirements.

The **order** of two inputs changes in 9.4% of the labelled pairs (1,975 of 20,910) and 10.2% of the compatibility pairs. A list sorted by the old
value would be sorted differently now. The engine is not meant for ranking.

Largest differences: `pair-dev-050` 71.3 → 39.0 (coverage 0.55), `pair-test-026` 72.0 → 40.5 (0.56), `pair-test-000` 81.9 → 54.3 (0.66);
files `social-no-headings` and `support-own-headings` 100 → 60 (coverage 0.6).

Mean width of the bounds of incomplete scores: 22.6 points (labelled), 29.6 (engine), 21.9 (free wording), 19.6 (compatibility).

## Inflation by unknown and by false decisions

One decided criterion at a time was changed; everything else stayed.

| Set | Failure → unknown: value rises, old | Mean / largest rise, old | New |
|---|---|---|---|
| Hand-made criteria | 13 of 18 | 18.1 / 50.0 | 0 of 18 |
| matching_v1, labelled | 1,002 of 1,010 | 4.8 / 25.6 | **0** |
| matching_v1, engine | 831 of 881 | 3.7 / 20.6 | **0** |
| Free wording | 18 of 129 | 0.5 / 7.5 | **0** |
| Compatibility | 42 of 42 | 6.2 / 13.3 | **0** |

**A false confirmation still raises the score.** If matching wrongly confirms an unmet requirement, the value rises by 9.6 points on average
(12.2 before) and by up to 30 (39.1 before) in the labelled set. The new formula makes it a little smaller, because the denominator no
longer shrinks, but no formula can repair a wrong decision.

The manipulation set of step 8.3 (744 real files per split, tool `run_step88a_benchmarks.py`) shows the same: adding *uncertain* text to a CV raised the
old value in 60 of 72 cases per split, by 7.6 points on average and up to 16.7. The new value rose in none. Hidden, copied and repeated text gains nothing in either.
Matching decisions of the manipulation and interpretation sets are identical to step 8.7A on all six splits.

## Many files with 100

| Compatibility | Old | New |
|---|---|---|
| Files shown as 100 | 150 of 201 | 85 of 192 |
| … of these, incomplete | **65** | **0** |
| PDF shown as 100 | 112 of 154 | 85 of 145 |
| Word shown as 100 | 38 of 47 | 0 of 47 |
| Word, mean | 97.6 | 72.7 (minimum) |

The 85 remaining values of 100 are complete: every check could run and none failed. Most test files have no fault, so many 100s are correct
([analysis of step 8.7](SCORING_SATURATION_ANALYSIS.md)).

**A Word file cannot reach 100 any more, and none of the 47 gets more than 83.3.** Page edges and overlaps cannot be checked without
rendering the file. The number says "at least 75 is proven", not "this Word file is worse than the PDF". Do not compare the two formats by the value.

## Where the two formulas agree

* Everything complete: identical.
* Nothing credited so far: both 0.
* The bounds are those of algorithm 2, except where conditions or an incomplete list remove them.
