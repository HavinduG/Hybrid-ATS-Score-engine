# Phase 9.1B: achievements and impact

29 December 2026. **There is still no Resume Strength score and no endpoint.** One category can be assessed internally. Everything rests on synthetic text by one author; nothing is calibrated or reviewed by people.

## Result

| Rule | Precision | Recall | State |
|---|---|---|---|
| ACH-001 concrete activity | 96.6% (84/87) | 100% (84/84) | eligible for experimental scoring |
| ACH-002 stated result | 100% (46/46) | **93.9% (46/49)** | **target missed**: unresolved, always open, keeps its weight |
| ACH-003 own contribution | 99.0% (102/103) | 100% (102/102) | eligible for experimental scoring |
| Figures | F1 95.5 | | used by the rules, never counted alone |

First and only scored run on 130 frozen statements, 10 CVs and 22 pairs. Details, intervals and all errors: [IMPACT_EVALUATION.md](IMPACT_EVALUATION.md).

## What was built

* Reader, figures and assessor: [ACHIEVEMENT_ANALYSIS.md](ACHIEVEMENT_ANALYSIS.md).
* Policy 1.1.0 with the list of rules that may count: [ACHIEVEMENT_RULE_ACTIVATION.md](ACHIEVEMENT_RULE_ACTIVATION.md). Policy 1.0.0 is unchanged and activates nothing.
* `assess_category`: internal result of one category with the shared arithmetic. `RuleDecision` can carry a range for open rules.
* `IMPLEMENTED_RULES` in the code was replaced by `experimental_scoring` in the policy, because activation has to be versioned. The test for it now checks policy 1.0.0.

## Checks

| Check | Result |
|---|---|
| Suite with active versions | 4,756 passed, 4 skipped, 1 expected failure |
| Suite with historical versions | 4,756 passed, 4 skipped, 1 expected failure |
| Unit tests again after the last change | 2,626 passed (3 tests more) |
| Security tests, mains power | 52 passed |
| Old scoring results | 6,288 of policies 2.x and 3,144 of 3.0.0 / 2.2.0 identical |
| Public API | identical to commit `c9b3cdf` |
| ruff, format, mypy (153 files), pip check | clean |
| Model files | 30 of 30 match |
| Deliberate faults in the new code | 15 of 17 noticed; the other two sit behind a second guard |
| Freezes | `phase9.1b-before-test`, `phase9.1b-final` |

## What went wrong on the way

* Two validation labels were changed to fit the output. Undone; frozen bytes restored and checked. The test labels were not touched.
* The first check with deliberate faults was worthless: its copy lacked a folder, so every test failed. Repeated correctly, it showed two missing tests, and one of them found a bug with dates (fixed after the test
  run; all saved answers stayed identical).

## To decide by a person

A salary line inside a job was read as an own activity. Its number earned nothing, so the frozen criterion counts as met. Whoever reads "no credit from unrelated numbers" more strictly has to withhold ACH-001 and ACH-003
too: one line in the policy.

## Limits

Synthetic text, same author for text, labels and code; English only; small groups per occupation (security: both results missed); the intervals of precision reach below 95%; copied job descriptions cannot be recognised;
self-reported statements are not verified; ACH-006, 007 and 008 are not implemented, ACH-009 only in part.

Human review: none, none simulated. Git: nothing staged, committed or pushed. Next: [handover to 9.1C](PHASE9_1C_HANDOVER.md), not started.
