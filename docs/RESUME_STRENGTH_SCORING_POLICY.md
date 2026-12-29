# Resume Strength: scoring policy 1.1.0

**What changed from 1.0.0** (phase 9.1B): the list `experimental_scoring` names the scored rules that passed their frozen test, RS-ACH-001 and RS-ACH-003. Texts of four achievements rules were made more precise.
Weights, prerequisites, limits and formulas are the same, and 1.0.0 is kept.

**Uncalibrated.** Weights and limits are design assumptions. The formulas are those of [SCORING_MATHEMATICS_V3.md](SCORING_MATHEMATICS_V3.md); nothing was added to them.

## Weights

| Category | Weight | Scored rules | One rule, if all apply |
|---|---|---|---|
| Achievements and impact | 0.30 | 3 | 0.10 |
| ATS compatibility | 0.25 | the criteria of the compatibility score | their weight there × 0.25 |
| Language and clarity | 0.20 | 3 | 0.0667 |
| Content completeness | 0.15 | 8 (7 if education does not apply) | 0.0188 (0.0214) |
| Professional evidence | 0.10 | 2 | 0.05 |

They must add up to 1.0; the loader refuses anything else. Rules of one category weigh the same, because no data says otherwise. The compatibility and job match weights are untouched.

**Known weakness:** a single achievements rule weighs 0.10, more than five times a completeness rule. If a rule turns out unreliable in 9.1B, the choice is to make it
experimental and accept fewer rules, never to move its weight quietly.

**Decided in 9.1B:** RS-ACH-002 missed its target. It stays a scored rule without activation, keeps its 0.10 and is always open. So the achievements category can prove at most 20 of its 30 points for now
([details](ACHIEVEMENT_RULE_ACTIVATION.md)).

## Formulas

With applicable weight *w* (sum 1 after rules that do not apply were removed) and credit *c*:

| Quantity | Formula |
|---|---|
| Value (documented minimum) | 100 × Σ w·c over evaluated rules |
| Upper bound | the same, with every open rule at its possible maximum |
| Coverage | Σ w of evaluated rules |
| Contribution | 100 × w·c; they add up to the value |

Rules that do not apply leave their category; the category keeps its weight. If a whole category does not apply, the others share its weight in proportion.

## States of a rule

| Decision | In the calculation |
|---|---|
| met | credit 1 |
| measured | a counted share, such as 2 of 3 jobs |
| unmet | credit 0; **known** shortfall, with its place or the reason |
| unknown with a known range, such as 1 to 3 of 3 entries | open; the bounds use that range |
| unknown, unsupported, no decision | open: lowers coverage, widens the bounds, never credit and never proof of a fault |
| not applicable | removed |
| applies only to some profiles, and the profile is unknown | open, and may not apply; the bounds include both |

A presence rule that is met, and an absence rule that is not met, must name a place in the document. Otherwise the decision is refused.

## Prerequisites

Without these there is no value **and there are no bounds**:

| Prerequisite | Reason |
|---|---|
| Document can be read | nothing to assess |
| Every scored rule has an analyser | today 2 of 16 have a tested one; this withholds every value until 9.1E |
| Supported language (`en`) | the reading rules are English. An unknown language counts as unsupported |
| At least one described job, project, study or activity | an empty CV cannot be judged for its descriptions |
| All text extracted (`unread` is empty) | a missing page may hold what seems to be missing |
| Compatibility score has bounds | otherwise the category could hide anything |

### The two old limits

| Limit | Decision |
|---|---|
| 60 words (compatibility) | **not used here.** A short CV of a student may be complete. One described entry is required instead. The compatibility score keeps its limit, so a CV below 60 words still gets no Resume Strength value, but it never gets a low one. |
| 50% coverage | **raised to 75%, provisional.** Compatibility and achievements alone reach 55%, although language and content were never looked at. With 75% at most 25 points can be open. |

## Which value is shown

| Situation | Status | Value | Bounds |
|---|---|---|---|
| all applicable rules decided | computed | complete score | equal to the value |
| coverage at least 75% | incomplete | "at least"; `value_meaning` says so | yes |
| coverage below 75% | insufficient_information | none | yes |
| prerequisite missing | insufficient_information | none | none |
| document unreadable, or analysers missing | unavailable | none | none |

A minimum must be worded as one ("at least 75, up to 100; 25% not checked"), never as "your CV scores 75".

## One cause, one deduction

* Two scored rules cannot have the same root cause; the loader refuses it.
* A cause that failed in compatibility is not counted again (`defers_to`). It is still shown.
* Rules that read the same words are listed in the [catalogue](RESUME_STRENGTH_RULE_CATALOG.md#the-same-words-several-rules); only one of them is scored.

## Checked by hand

25 cases in [cases.yaml](../evaluation/datasets/resume_strength_math_v1/cases.yaml), worked out before the code. Their inputs are invented and are no analysis of a CV.

| Case | Calculation | Result |
|---|---|---|
| R03 compatibility 80, rest met | 75 + 0.25 × 80 | 95 |
| R05 compatibility 75 with a quarter open | 75 + 0.25 × 75, and not 100 | at least 93.75, up to 100 |
| R10 no career profile | education may not apply | at least 98.125, up to 100 |
| R13 evidence does not apply, one achievement rule unmet | 80 / 90 | 88.9 |
| R15 policy 1.0.0: no analysers | – | none, no bounds |
| R16 contact missing in both | 75 + 0.25 × 90 | 97.5, not 95.6 |
| R21 coverage 70% | – | none, bounds 70 to 100 |

## Changing it

Released versions are immutable. New weights, rules, limits or activations need a new file. Changing a limit after seeing a frozen test makes that test a development set.
