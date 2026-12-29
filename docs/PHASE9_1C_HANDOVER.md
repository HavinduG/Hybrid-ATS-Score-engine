# Handover to phase 9.1C: language, clarity and brevity

Phase 9.1C has **not** been started. Before: [PHASE9_1B_REPORT.md](PHASE9_1B_REPORT.md).

## State

| Part | Value |
|---|---|
| Active versions (`.env`) | parsing 1.2.0, extraction 1.3.0, matching 1.5.0, compatibility 1.2.0, scoring 3.0.0; unchanged |
| Resume Strength policy | 1.1.0 (achievements: ACH-001 and ACH-003 may count as an experiment); 1.0.0 kept. No `.env` setting, no endpoint |
| Scored rules without a passed test | 14 of 16 |
| Freezes | `phase9.1b-before-test`, `phase9.1b-final` |

## To reuse

* `AchievementAssessor.analyse(...)` returns every statement with place, entry, section and exclusion. LNG rules should read these statements and not split the text again.
* `assess_category(category, decisions, context, policy)` works for any category except compatibility.
* `RuleDecision.least` and `most` carry "2 to 3 of 4" for open rules.
* `experimental_scoring` in the policy is the only switch. Add a rule there only in a new policy version and after its frozen test.
* "Worked on various tasks" already counts in ACH-001; LNG-003 stays advice ([catalogue](RESUME_STRENGTH_RULE_CATALOG.md#the-same-words-several-rules)).

## Open from 9.1B

| Point | Where |
|---|---|
| ACH-002 missed its recall target; needs new sentences by another author | [activation](ACHIEVEMENT_RULE_ACTIVATION.md) |
| "15 user manuals" is taken for people | `_PEOPLE_UNIT_RE` in the reader |
| A label such as "Salary expectation" is read as a duty | `_other_subject` |
| A result in the next sentence with another subject is not joined | assessor |
| ACH-006, 007, 008 not implemented; 009 only in part | – |
| The known test sentences are development data from now on | [evaluation](IMPACT_EVALUATION.md) |

## Decide first

* What does "clear language" mean for someone who writes English as a second language? No rule may punish that.
* Can the grammar and length rules reach a target at all without a language model? If not, they stay advice.

## Must stay true

Released policies, datasets, freezes and results are not edited. No invented figures. No job description. Reviewers are never simulated. The user commits.
