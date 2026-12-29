# Handover to step 8.8A

Step 8.8A has **not** been started. Results of the step before: [PHASE8_7A_REPORT.md](PHASE8_7A_REPORT.md).

## State

| Part | Value |
|---|---|
| Active versions (`.env`) | parsing 1.2.0, extraction 1.3.0, matching 1.5.0, compatibility 1.2.0, scoring 2.7.0 |
| Code defaults (historical) | parsing 1.1.0, extraction 1.0.0, matching 1.1.0, compatibility 1.1.0, scoring 2.2.0 |
| Rollback of step 8.7A | extraction 1.2.0, matching 1.4.0, scoring 2.6.0, **all three together** |
| Freezes | `phase8.7a-before-test-split`, `phase8.7a-final` (`freeze.py verify NAME --config 1.2.0 --profile phase8_7a`) |
| Data | `evaluation/datasets/reliability_v2`; its test split is now **exposed** |
| Source control | step 8.7 is commit `12c7fab`; step 8.7A is **not committed**, nothing was pushed |

`verify` of the first freeze now lists files changed after it: the evaluation runner, the look-ahead limit in
`jd_statements.py`, its test and the documents.

## Input for the scoring mathematics

| # | Finding | Example |
|---|---|---|
| 1 | An open criterion leaves the denominator, so a proven failure weighs more when something else is open | compatibility: 86.667 instead of 90 |
| 2 | 100 may mean "nothing found in the part that could be checked" | 14 of the 40 files with 100 on the 8.7 test were `incomplete` |
| 3 | A CV with fewer than 60 words gets no number | two graduate CVs with 47 words |
| 4 | The same effect in Job Match: an unresolved condition leaves the denominator | "Excel" missing, "Docker, if working remotely" open, "Tableau" missing: 0.0 at coverage 0.6. If the condition applies: 40.0 |
| 5 | A better reading can *remove* a number: coverage under 0.5 gives none | test pair 2: expected 66.7, engine none, bounds 40 to 100 |
| 6 | One false confirmation or missed condition moves the category by about 20 points with five skills | [SCORING_ERROR_ANALYSIS.md](SCORING_ERROR_ANALYSIS.md) |

Items 1 and 4 are the same decision: show bounds first, or keep open weight in the denominator. It needs a policy
decision and a new `algorithm_version`.

## Errors in the input that arithmetic cannot repair

Scores rest on readings that are wrong in about a quarter of new wordings, see
[REMAINING_ERROR_BACKLOG.md](REMAINING_ERROR_BACKLOG.md). 5 of 17 conditions are read as unconditional without a
warning. Do not calibrate weights on such readings: the weights would learn the reading errors. Tests of the
formulas should use the reference requirements and statuses (mode D of `run_reliability_v2.py`).

## Must stay true

* Do not edit released configurations, datasets, labels, freezes or result folders.
* `run_matching_benchmark.py` without `--label` **overwrites** the historical result.
* Three separate scores, never one combined number. Resume Strength is Phase 9.1 (provisional weights 30, 25, 20, 15, 10).
* MiniLM stays advisory. Nothing is downloaded. Reviewers are never simulated.
* Run the security tests alone: they measure time and fail when a benchmark runs beside them.
