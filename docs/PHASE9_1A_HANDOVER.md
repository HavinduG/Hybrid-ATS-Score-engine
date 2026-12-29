# Handover to phase 9.1A

Phase 9.1A has **not** been started. Results of the step before: [PHASE8_8A_REPORT.md](PHASE8_8A_REPORT.md).

## State

| Part | Value |
|---|---|
| Active versions (`.env`) | parsing 1.2.0, extraction 1.3.0, matching 1.5.0, compatibility 1.2.0, scoring 3.0.0 |
| Code defaults (historical) | parsing 1.1.0, extraction 1.0.0, matching 1.1.0, compatibility 1.1.0, scoring 2.2.0 |
| Rollback of step 8.8A | scoring 2.7.0 alone |
| Freezes | `phase8.8a-before-evaluation`, `phase8.8a-final` (`freeze.py verify NAME`) |
| Source control | step 8.7A is commit `a0ee3e6`; step 8.8A is **not committed**, nothing was pushed by this step |
| Human review | postponed; 512 rows, workbooks, packages and rubrics are unchanged |

## What 9.1A is

Definitions, a rubric, a category policy and labelled examples for Resume Strength. **No scoring code.** Proposal and reusable parts:
[RESUME_STRENGTH_ARCHITECTURE.md](RESUME_STRENGTH_ARCHITECTURE.md).

## To decide first

1. What counts as an achievement without a number, with examples and counter-examples.
2. Which criteria each category has, and which of them software can decide with evidence. The rest is advice, not score.
3. How the ATS Compatibility range enters its 25% (bounds, not only the minimum).
4. How career stage is found, and what does not apply to graduates and career changers.
5. How a documented minimum is worded in a text review: "at least 40" may discourage people more than it informs them.
6. Whether an offline grammar checker is acceptable (licence, size). None is installed.

## Problems that remain

* Reading errors decide the quality of every score: [REMAINING_ERROR_BACKLOG.md](REMAINING_ERROR_BACKLOG.md).
* Fewer than half of the job descriptions in free wording get a job match value, because words remain unread.
* A Word file cannot have a complete compatibility score without rendering.
* No weight, credit or threshold has been calibrated, and no person has rated a score.

## Must stay true

* Do not edit released configurations, datasets, labels, freezes or result folders.
* `run_matching_benchmark.py` without `--label` **overwrites** the historical result.
* Three separate scores, never one combined number. Weights 30, 25, 20, 15, 10 are provisional.
* Read `value_meaning` before using `value`. Never mix numbers of 2.x and 3.0.0.
* No invented achievements or figures in a suggestion. MiniLM stays advisory. Nothing is downloaded. Reviewers are never simulated.
