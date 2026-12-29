# Phase 9.1A: Resume Strength foundation

29 December 2026. **No CV gets a Resume Strength value yet, and none was calculated.** Nothing is calibrated or reviewed by people. The two existing scores are unchanged.

## 1. Source control

| Point | State |
|---|---|
| Remote | `origin` = `github.com/HavinduG/Hybrid-ATS-Score-engine`, `main` at `466f436` "Initial commit" |
| Step 8.8A | **Already contained in `466f436`.** The repository was created anew before this phase; the working tree was clean and the freeze `phase8.8a-final` matched. A separate commit would have been empty, so none was made |
| Older commit ids in documents (`a0ee3e6`, `12c7fab` …) | no longer exist in this repository. Those documents are historical and were not edited |
| Development branch | `phase9-1a-resume-strength`, from `main`, local only |
| `grep.exe.stackdump` | A crash note of a command line tool that came into the first commit. It is no longer tracked, `*.stackdump` is ignored, and the file stays on disk. It remains in the pushed commit, because history is not rewritten |
| Not tracked | `.env`, virtual environment, model files |
| Phase 9.1A | not committed, not pushed |

## 2. Security tests

On mains power: **52 passed in 7.66 s**. The test that took 3.5 s on battery took 0.71 s (limit 3.0 s). The time grows in line with the input (0.17, 0.35, 0.63 s for one, two, four parts), so the cause was the
slowed processor and not the code. No limit was changed. Final run at the end of this phase: see section 7. On battery this test can fail again.

## 3. What was built

[Architecture](RESUME_STRENGTH_ARCHITECTURE.md): models, policy schema, policy 1.0.0, calculation. The formulas of scoring 3.0.0 are used as they are; `calculate_score` now also accepts the new policy.
Criteria, evidence, advice, coverage and bounds are the existing models.

[43 rules](RESUME_STRENGTH_RULE_CATALOG.md):

| | Total | Scored later | Imported | Experimental | Advice | Not evaluable |
|---|---|---|---|---|---|---|
| Achievements and impact (0.30) | 10 | 3 | | 4 | 2 | 1 |
| ATS compatibility (0.25) | 1 | | 1 | | | |
| Language and clarity (0.20) | 12 | 3 | | 3 | 4 | 2 |
| Content completeness (0.15) | 12 | 8 | | | 4 | |
| Professional evidence (0.10) | 8 | 2 | | 3 | 2 | 1 |
| **Total** | **43** | **16** | **1** | **10** | **12** | **4** |

Local language tools: spaCy 3.8 with `en_core_web_sm` (word classes, sentence structure) is installed. There is no spelling or grammar checker, so LNG-010 and LNG-011 are "not evaluable". Nothing was installed.

## 4. Decisions

| Decision | Reason |
|---|---|
| Compatibility enters with its criteria, not with its number | only so its open parts, bounds and causes stay correct |
| Minimum coverage 75% instead of 50% | compatibility and achievements alone reach 55% |
| No limit of 60 words; one described entry instead | a short CV is not a weak one |
| Without a career profile, profile rules stay open | the profile is never guessed. This replaces the earlier idea of deriving it from dates |
| Vague wording is not scored | it is the same fault as "no concrete activity" |
| A figure is never required | many good results have none |
| No value until **all** 16 rules have an analyser | a partial value would look like a judgement of the CV |

## 5. Reference cases

25 cases with results worked out by hand before the code ([data](../evaluation/datasets/resume_strength_math_v1/README.md)). In the first run six failed because the cases named rules by a wrong ID; the IDs were
corrected and **no expected number was changed**. All 25 pass. Also: 150 random cases in which information is lost (the minimum never rises), and 4 real files whose compatibility bounds and coverage carry over exactly.
11 safeguards were broken on purpose in a copy; the tests noticed all 11.

## 6. Existing scores

| Check | Result |
|---|---|
| Results of policies 2.x, before and after | 6,288 compared, 0 different |
| Results of policy 3.0.0, before and after | 3,144 compared, 0 different |
| API schema | one difference: `resume_strength` is a further allowed word for `score_type`. No endpoint returns it |
| Released configurations, datasets, results, reviewer files | unchanged |
| MiniLM | advisory only; 30 of 30 model files have the recorded checksums |

## 7. Tests

| Check | Result |
|---|---|
| Full suite, active versions | 4,673 passed, 4 skipped, 1 expected failure |
| Full suite, historical defaults | 4,673 passed, 4 skipped, 1 expected failure |
| of these new for this phase | 223 |
| Security tests, run alone | 52 passed in 6.37s |
| ruff, formatting, mypy strict (149 files), pip check | no findings |

Freeze: `phase9.1a-foundation` (`freeze.py verify phase9.1a-foundation`), 1,799 files and 13 packages.

## 8. Limits

* Rules, weights and limits are assumptions. Whether they describe a good CV is not known.
* One achievements rule will weigh 0.10. An error of its analyser costs or gives ten points.
* The clause reading that ACH-001 to 003 need read 74% of new wordings correctly in step 8.7A. They may miss their target of 95% and stay experimental.
* A Word file never has a complete compatibility score, so it can never have a complete Resume Strength value either.
* English only.
* The reference cases test arithmetic. They say nothing about CVs.
* The human rubric is a draft that nobody has tried.

## 9. Production readiness

Not ready, and not meant to be: no analysers, no endpoint, no calibration, no human review. Next: [9.1B](PHASE9_1B_HANDOVER.md), not started.
