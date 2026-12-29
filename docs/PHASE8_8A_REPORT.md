# Step 8.8A report: scoring mathematics and uncertainty

29 December 2026. All data are synthetic, and all labels and reference cases were written by the AI assistant that also wrote the code. No person has
reviewed a score. The figures show that the arithmetic is consistent. They are **no evidence of real-world accuracy**.

## 1. Source control status

* Step 8.7A was committed as approved: `a0ee3e6` on `phase8-steps-8.3-8.6`.
* **Step 8.8A is not committed. This step pushed nothing** and rewrote no history.
* During the step the checkout changed to `main`, which holds a merge of step 8.7A (`59fb7a7`, also on `origin/main`) that this step did not make. Its files
  equal `a0ee3e6` except for `grep.exe.stackdump`, a crash note of a search tool that is now part of `main`. The uncommitted changes are in this checkout.

## 2. Executive summary

* **Fixed:** knowing less no longer gives a better score. If a failed criterion becomes unknown, the value stays the same. Before, it rose in 1,002 of 1,010 cases, by
  up to 25.6 points.
* The value of an incomplete score is now a *documented minimum* with bounds. Complete scores are unchanged.
* If the engine knows that requirements or pages were not read, it gives no number.
* **The price:** of 76 pairs with job descriptions in free wording only 34 get a job match value (before: 66). A Word file gets at most 83.3 for compatibility, because two
  checks need rendering.
* The five conditions that step 8.7A read as unconditional now stay open. That is a corrected regression on known sentences, not new accuracy.
* No weight, credit or threshold was changed. Nothing is calibrated.
* **One security time limit failed on the final run** (3.5 s against 3.0 s) with the laptop on battery. The code it measures is unchanged; see section 17.

## 3. Reproduced mathematical failures

Reproduced with policy 2.7.0 before the change; the same input with 3.0.0 on the right.

| Failure | 2.7.0 | 3.0.0 |
|---|---|---|
| "Expert in PostgreSQL" (level cannot be verified), Excel and SQL confirmed | 100 | 66.7, minimum, bounds 66.7 to 100 |
| Failure becomes unknown: Docker not evidenced → "Docker if required by the client" | 50 → 100 | 50 → 50, bounds 50 to 100 |
| Confirmed becomes insufficient, the rest failed | falls | falls by the same proven credit |
| Statement not understood ("juggle flaming torches"), the rest confirmed | 100 | no value; known part 80 to 100 |
| Checks that cannot run for a Word file | 100 | 75, minimum, bounds 75 to 100 |
| One of the pages not read | 85 | no value; known part 85 |

## 4. Conditional requirement regression status

**Corrected with a narrow rule.** The four regressed statements and a fifth missed one (Budgeting, Power BI, Infection control, Moodle, MATLAB) are open. If extraction
reports words of a clause that are in no requirement, that requirement is not decided. The rule knows none of the exposed words. On 395 job descriptions it opens 20
more requirements, about 14 of them needlessly, all where the value is withheld anyway. Not detected: a limit in a separate sentence or a heading, and words
that were wrongly read as part of the requirement ([details](SCORE_UNCERTAINTY_POLICY.md#conditions-that-were-read-as-unconditional)).

## 5. Alternative scoring policies

A evaluated only, B fixed denominator, C documented minimum with bounds, D complete scores only. A rewards missing knowledge. B shows a minimum as if it were a result.
D leaves 5 of 225 labelled pairs. [Comparison](SCORING_AGGREGATION_COMPARISON.md).

## 6. Selected scoring formula and rationale

C: `value = 100 × proven credit / all applicable weight`, which is also the lower bound. It cannot rise by losing information, equals the old score when
everything is known, and its parts add up. [Formulas](SCORING_MATHEMATICS_V3.md).

## 7. Score availability policy

`computed` → complete score; `incomplete` → documented minimum; `insufficient_information`, `unavailable`, `not_applicable` → no value, never 0.
`value_meaning` says which one it is. [Policy](SCORE_UNCERTAINTY_POLICY.md).

## 8. Coverage and uncertainty treatment

Coverage is the evaluated share of the applicable weight, as before. The 50% limit and the 60 words were reviewed and kept, because no data supports
other numbers. Below 50% there is no value, but the bounds stay. Bounds are no confidence intervals and do not see reading errors.

## 9. Conditional applicability treatment

An undecided condition may remove a requirement from the denominator. The simple bounds still hold for all combinations (proof in the formula document, and a test that tries all of them).
They may be wider than needed. If everything known is conditional, there are no bounds.

## 10. Hand-calculated reference results

50 cases (30 job match, 10 compatibility, 10 whole texts), written before the formula; recalculated with exact fractions outside the engine: 50 of 50 agree. The engine
gives **50 of 50**.

## 11. Mathematical invariant results

1,068 tests, most of them on 200 random sets each: all pass. Acceptance criteria:

| Criterion | Target | Result |
|---|---|---|
| Reference scenarios | 100% | 50 of 50 |
| Arithmetic consistency, sum of the contributions | 100% | 100%; also 96 of 96 server responses recalculated outside the engine |
| Unknown-denominator inflation of the value | 0 | 0 of 2,080 failed → unknown changes |
| Duplicate scoring | 0 | 0; a second criterion with the same identity is an error |
| Invalid bounds | 0 | 0 |
| Incomplete result shown as complete | 0 | 0; limited to what the engine knows to be missing |
| Evidence integrity | 100% | 0 violations in 19,729 quoted places |
| Repeatability | 100% | 2,232 of 2,232 files; comparison identical twice |
| Semantic isolation | 100% | same scores with MiniLM on, off and missing |

All are met. They are properties of the calculation, not of the reading.

## 12. Old versus new score comparisons

| Set | Mean old → new | Largest drop | Values available |
|---|---|---|---|
| matching_v1, labelled decisions | 37.8 → 29.2 | 32.3 | 205 → 205 of 225 |
| matching_v1, engine | 31.2 → 21.9 | 33.8 | 209 → 209 of 225 |
| Free wording | 1.8 → 1.8 | 8.3 | 66 → 34 of 76 |
| Compatibility files | 98.0 → 90.1 | 40.0 | 201 → 192 of 213 |

No value rose. A wrong confirmation still raises the score by 9.6 points on average (12.2 before). The order of about one pair in ten changes.

## 13. Score saturation analysis

Compatibility files shown as 100: 150 → 85. The 65 that disappeared were all incomplete. The remaining 85 are complete, without a finding; most test files have no fault. Scores
were not lowered to look stricter.

## 14. API changes and migration

Same endpoints and names; **the meaning of `value` changed for incomplete results**. New: `value_meaning`, `evaluated_only_value`, `inventory`, `applicability`,
`applicability_uncertain`, warning `SCO-106`. [Migration](SCORING_API_MIGRATION.md).

## 15. Configuration versions

| Part | Active | Before |
|---|---|---|
| Scoring policy / algorithm | **3.0.0 / 3.0.0** | 2.7.0 / 2.2.0 |
| Extraction, matching, parsing, compatibility | 1.3.0, 1.5.0, 1.2.0, 1.2.0 | unchanged |

Rollback: scoring 2.7.0 alone. 6,288 results of older policies are identical between the committed and the new code. An unknown version and a policy that does not cover the
active versions stop the server at start; both were tried.

## 16. Performance

Measured on battery with the processor at about 45%, so compare only the columns.

| | 2.7.0 | 3.0.0 |
|---|---|---|
| Scoring one job match, median / p95 | 7.5 / 10.5 ms | 7.7 / 10.6 ms |
| 10,000 criteria | 330 ms, 6.5 MB | 348 ms, 6.4 MB |
| Combined request, one-page PDF (committed / new code) | 5.7 s | 5.6 s |
| Combined request, Word | 5.1 s | 4.9 s |

Nearly all of a request is the start of the separate parser process. In step 8.7A the same kind of request took 1.1 s. First request with MiniLM: 34 s, for loading the model.

## 17. Automated tests

| Suite | Active versions | Historical defaults |
|---|---|---|
| All groups except security | 4,450 passed, 4 skipped, 1 expected failure | the same |
| Security, alone | 51 passed, **1 failed** | 51 passed, **1 failed** |

* The failure is `test_cv_extraction_is_bounded[slashes]`, 3.5 s against 3.0 s. The committed code needs the same time (3.4 s), the time grows linearly with the text, and a plain counting loop
  took 10 s on the same computer. The cause is the throttled processor. **The limit was not changed; the test must be repeated with the charger connected.**
* Time limits: the limit that step 8.7A widened from 5 to 15 s now also checks growth: twice the text must take less than three times as long, in processor time. That finds quadratic
  reading on any computer. 15 s remains as a second limit. Speed itself is measured in section 16.
* 18 older tests expected the old value of incomplete results. The old numbers are still checked, now as `evaluated_only_value`.
* The manipulation and interpretation evaluations ran again on real files (six splits). Those of extraction (8.5), experience (8.6), document analysis (8.7) and clause reading (8.7A) did not,
  because their code is byte-identical to the last freeze.
* ruff, format, strict mypy (146 files) and `pip check` are clean. The 30 files of the four models match their registered hashes.
* Local server: three endpoints, both policies; separate and combined scores are equal; one parse and one CV extraction; compatibility does not depend on the job description.

## 18. Modified files

* Source: `domain/scoring.py`, `scoring/aggregation.py`, `scoring/policy.py`, `scoring/job_match.py`, help text in `api/routes/scoring.py`.
* Configuration: new `config/scoring/v3.0.0.yaml`; `.env` and `.env.example` (scoring version only).
* Data and tools: `scoring_math_v1`, `run_scoring_policies.py`, `run_step88a_benchmarks.py`, profile `phase8_8a` in `freeze.py`, new result folders, two freeze records.
* Tests: new `test_scoring_math_v3.py`; `versions.py` and five test files adapted.
* Documents: six new; README, architecture, plan and four others updated.
* No released configuration, data set, label or result was changed.

## 19. Remaining accuracy limitations

* Wrong readings decide the score, and no formula repairs them ([backlog](REMAINING_ERROR_BACKLOG.md)).
* `inventory.established` means "nothing is known to be missing". What extraction drops without a trace is not seen.
* A minimum can be read as a bad result if an interface shows only the number. PDF and Word values are not comparable.
* Weights, credits, 50% and 60 words are assumptions.

## 20. Human-review status

Postponed. The 512 rows, workbooks, packages and rubrics are unchanged. No reviewer was simulated.

## 21. Resume Strength foundation readiness

Contributions, eligibility, coverage, bounds, applicability, single counting and calibration data can be reused; the open decisions are listed in
[RESUME_STRENGTH_ARCHITECTURE.md](RESUME_STRENGTH_ARCHITECTURE.md). Weights stay provisional (30, 25, 20, 15, 10). **Nothing was implemented.**

## 22. Production readiness

**Not ready for production.** The arithmetic is now consistent, but reading errors, missing calibration and missing human review remain, and the API has no login. Suitable for
local, explained use.

## 23. Readiness for Phase 9.1A

Ready to start with definitions and a rubric. Not started. [Handover](PHASE9_1A_HANDOVER.md).
