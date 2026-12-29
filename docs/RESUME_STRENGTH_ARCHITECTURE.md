# Resume Strength: architecture

**State: phase 9.1B.** Foundation (9.1A) and the achievements category (9.1B) exist. Two of 16 scored rules may count as an experiment. 14 are open, so **no CV gets a Resume Strength value** and no endpoint exists.
Nothing is calibrated.

## Three separate assessments

| Score | Question | Needs a job description | State |
|---|---|---|---|
| ATS Compatibility | Can software read this file correctly? | no | active |
| Job Match | How much of this job's stated needs does the CV give evidence for? | yes | active |
| Resume Strength | How clearly does the CV present the person's own work? | no | one category, internal |

They are never merged into one number. None is a probability of an interview or a job, and none ranks or rejects people. Compatibility has its own score **and** is a quarter of
Resume Strength, so the two must never be added up.

Resume Strength cannot depend on a job description: neither `assess()` nor its context and decision models have a place for one, and a test checks that.

## Functional reference

Public pages of Resume Worded were read on 24 December 2026 for the kind of function offered: [score](https://resumeworded.com/score),
[targeted resume](https://resumeworded.com/targeted-resume), [score help](https://help.resumeworded.com/article/33-how-is-my-score-calculated) (dated 2020, no weights published).
They describe a general review of a CV, a separate comparison with one job, and a weighted total. No wording, check, band, threshold, interface or method was taken.
Categories, rules and texts here are this project's own; the weights were set by the project owner.

## Parts

| Part | File | Content |
|---|---|---|
| Domain models | [resume_strength.py](../src/ats_engine/domain/resume_strength.py) | categories, career profiles, rule classes, decisions, findings, assessment |
| Policy schema | [resume_policy.py](../src/ats_engine/scoring/resume_policy.py) | strict validation of the catalogue |
| Policy | [v1.1.0.yaml](../config/resume_strength/v1.1.0.yaml) | weights, prerequisites, 43 rules, list of rules that may count ([v1.0.0](../config/resume_strength/v1.0.0.yaml) is kept) |
| Achievements | [achievements/](../src/ats_engine/achievements/) | statements of a CV → decisions about the ACH rules ([how](ACHIEVEMENT_ANALYSIS.md)) |
| Calculation | [resume_strength.py](../src/ats_engine/scoring/resume_strength.py) | `assess`: from decisions to a score; `assess_category`: one category alone, for diagnosis |
| Shared arithmetic | [aggregation.py](../src/ats_engine/scoring/aggregation.py) | unchanged formulas; it now also takes this policy |

## Flow

```
parsed CV ─► extraction ─► eligibility (8.3) ─► clause reading (8.7A) ─► analysers (9.1B–9.1D) ─► RuleDecision
                                                                                                      │
compatibility score ──► its criteria, unchanged ─────────────────────────────────────► assess() ─► calculate_score
                                                                                                      │
                                                                     ResumeStrengthAssessment (score, findings, advice)
```

One parse and one extraction serve all three scores.

`assess_category` is internal. It returns bounds and coverage within one category, never a score of the CV. Nothing in the service or the API calls it yet (9.1E).

## Reused, not built again

| Requested model | Used here |
|---|---|
| ResumeStrengthCategory, CareerProfile, ResumeStrengthFinding, ResumeStrengthAssessment | new, because nothing similar existed |
| ResumeStrengthCriterion | `ScoreCriterion` |
| ResumeStrengthEvidence | `EvidenceReference` (a place in the document, never CV text) |
| ResumeStrengthRecommendation | `ScoreRecommendation` |
| Rule applicability | `ResumeRule.applies_to()` and the criterion states |
| Evaluation completeness | `ScoreCoverage`, `ScoreBounds`, `ScoreInventory`, `Prerequisite` |
| Rule eligibility | `RuleClass`, `RuleEligibility`, `EvaluationMethod` |

## How compatibility enters

The category takes over the **criteria** of the finished compatibility score with the weight each had there. So its minimum, bounds, coverage and causes carry over exactly, and a
part that is open stays open. The value is never copied: 75 with a quarter unknown is not "75".

| Compatibility score | Effect |
|---|---|
| complete | the category is complete |
| incomplete, with bounds | same minimum, bounds and coverage in the category |
| no value because of low coverage, but with bounds | bounds carry over; whether Resume Strength has a value depends on its own coverage |
| page unread, or prerequisite missing (no bounds) | Resume Strength has no value and no bounds |
| unavailable | Resume Strength is unavailable |

`ResumeStrengthAssessment.compatibility` keeps the status, value, meaning, coverage, bounds and version of the original.

A content rule may name compatibility causes in `defers_to`. If one failed there, the rule is not counted again; if one is open there, a missing thing stays open here, because the file may
hold it in a form that could not be read.

## Rules of the engine

1. **No invented content.** Advice may ask for a figure "only if you know it". It never supplies one.
2. **Figures are optional.** No scored rule asks for a number.
3. **No penalty for having no employment.** Projects, studies and voluntary work fill the same rules.
4. **Career profile is chosen by the person.** It is never derived. Unknown: rules that depend on it stay open.
5. **No judgement** of name, age, gender, nationality, photo, gaps, length of employment, employer or university.
6. **Unsure means open.** Neither passed nor failed.
7. **Hidden text and piles of keywords earn nothing.** A scored decision that rests on such text is refused with an error.
8. **Unimplemented is not passed.** A decision about a scored rule that is not in `experimental_scoring` of the policy is refused by `assess` and stays open in `assess_category`.
9. Local, free, CPU only, deterministic, versioned. No text generation.

## Versions

`config_version` (1.0.0, 1.1.0) is its own series; `algorithm_version` 3.0.0 is the shared arithmetic. Only compatibility scores of scoring policy 3.0.0 are accepted: older values are averages of what
was evaluated and no minimum. No `.env` setting exists yet, because nothing can be activated (9.1E).

## Related documents

[Rule catalogue](RESUME_STRENGTH_RULE_CATALOG.md) · [scoring policy](RESUME_STRENGTH_SCORING_POLICY.md) · [human rubric](RESUME_STRENGTH_HUMAN_RUBRIC.md) ·
[evaluation plan](RESUME_STRENGTH_EVALUATION_PLAN.md) · [API contract](RESUME_STRENGTH_API_CONTRACT.md) · [external comparison](EXTERNAL_SCORE_COMPARISON_PROTOCOL.md) ·
[achievements](ACHIEVEMENT_ANALYSIS.md), [their evaluation](IMPACT_EVALUATION.md) and [activation](ACHIEVEMENT_RULE_ACTIVATION.md) · reports [9.1A](PHASE9_1A_REPORT.md), [9.1B](PHASE9_1B_REPORT.md) · [handover to 9.1C](PHASE9_1C_HANDOVER.md)
