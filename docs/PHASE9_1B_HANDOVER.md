# Handover to phase 9.1B: achievements and impact

Phase 9.1B has **not** been started. Before: [PHASE9_1A_REPORT.md](PHASE9_1A_REPORT.md).

## State

| Part | Value |
|---|---|
| Active versions (`.env`) | parsing 1.2.0, extraction 1.3.0, matching 1.5.0, compatibility 1.2.0, scoring 3.0.0; unchanged |
| Resume Strength policy | 1.0.0, not activated anywhere |
| Implemented rules | none (`IMPLEMENTED_RULES` in [resume_strength.py](../src/ats_engine/scoring/resume_strength.py)) |
| Freeze | `phase9.1a-foundation` (`freeze.py verify phase9.1a-foundation`) |

## Rules of this phase

| First: scored | Then: shown, never counted |
|---|---|
| ACH-001 concrete activity | ACH-004 number, ACH-005 kind of a number |
| ACH-002 a result, with or without number | ACH-006 improvement, ACH-007 scope, ACH-008 state of a project |
| ACH-003 own contribution | ACH-009 claim without described work |

ACH-005 comes before ACH-002 in the code: a year or a version must never pass as a result.

## Plan

1. Write S-dev, S-val and S-test for these rules ([plan](RESUME_STRENGTH_EVALUATION_PLAN.md)); freeze S-test before the code.
2. One analyser that reads each described entry once and returns decisions for all ACH rules, on eligible text only (`EligibilityMap`).
3. Reuse `matching/clauses.py` and `matching/interpretation.py` for own part, plans, negation and conditions. Their known limit: 74% of new wordings read correctly. Unsure stays open.
4. Pairs P for this category, in particular numbers and personal characteristics.
5. Read S-test once. Add only rules that reach the limits to `IMPLEMENTED_RULES`.
6. No value yet: 13 scored rules of other categories still miss their analysers.

## Decide first

* What counts as a result without a number. Proposal: a change for someone or something, not only a finished task.
* Care, retail and craft: much good work is steady work. ACH-002 needs only one result in the whole CV; is even that fair for every occupation? If not, make it experimental.
* If a rule fails its test, the category may be left with one or two rules of 0.10 to 0.30. A new policy version has to decide that, before 9.1E.

## Must stay true

* No analyser may set `met` without a place in the document. No advice may contain an invented figure or a ready sentence with facts.
* No new packages or models. MiniLM stays advisory and outside this score.
* Released policies, datasets, freezes and results are not edited. Reviewers are never simulated. Nothing is pushed.
