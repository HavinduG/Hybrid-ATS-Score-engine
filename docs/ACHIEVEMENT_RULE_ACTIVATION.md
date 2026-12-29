# Achievements rules: what counts

Policy [1.1.0](../config/resume_strength/v1.1.0.yaml). Weights, root causes and eligibility are those of 1.0.0, which is unchanged. **Everything is uncalibrated and rests on synthetic text.**

## State of each rule

| Rule | Implemented | State |
|---|---|---|
| ACH-001 concrete activity | yes | **eligible for experimental scoring** |
| ACH-002 stated result | yes | **unresolved**: recall 93.9%, target 95%. Keeps its weight, always open, gives advice |
| ACH-003 own contribution | yes | **eligible for experimental scoring** |
| ACH-004 result has a figure | yes | advisory, never counted |
| ACH-005 no unrelated numbers | yes | advisory; works as a guard inside the reader |
| ACH-009 claim without content | in part | experimental, shown, never counted, not tested on its own |
| ACH-006 problem and improvement | no | experimental, not implemented |
| ACH-007 scope | no | experimental, not implemented (scope figures are only kept with the statement) |
| ACH-008 state of a project | no | experimental, not implemented |
| ACH-010 truth of a statement | no | not evaluable |

The list `experimental_scoring` in the policy decides. The limits were written down before the code ([frozen.json](../evaluation/datasets/achievements_v1/frozen.json)): precision **and** recall of 95% on the frozen test, all zero
criteria, all control pairs.

ACH-002 was not repaired after the test. The three missed sentences are known now, so a repair could not be tested with them.

## Calculation

Formulas: scoring 3.0.0. The three rules weigh the same: 0.10 each in the whole score.

| | ACH-001 | ACH-002 | ACH-003 |
|---|---|---|---|
| Unit | described entry (job, placement, voluntary work, project) | whole CV | whole CV |
| Full credit | every entry has one concrete own activity | one own result (not used yet) | one statement with a clear own part |
| Partial | share of entries | – | – |
| No credit | entry with only vague statements | **never** | only others, plans or presence |
| Open | entry not understood, only about others, repeated, visibility unknown | no result recognised | only "we" or a passive without a person |

* More lines or more pages earn nothing: one good statement fills an entry.
* An open entry widens the bounds: with 1 of 3 certain and 2 open the rule gives 33 to 100%.
* The weight of ACH-002 does not move to the two others. So the category can prove at most 66.7 of 100, and that is no fault of the CV.
* No result is never a fault. Care, driving, cleaning and confidential work often have none to name.
* The career profile changes nothing.

Prerequisites for a category result: one described entry, English, all text read. Otherwise there are no bounds and the reason is given.

## Examples

| CV (one job, unless stated) | Certain | Possible |
|---|---|---|
| "Reduced report preparation time by 30% with a Python script." | 66.7 | 100 |
| The same without the figure | 66.7 | 100 |
| "Cooked lunch for a nursery." | 66.7 | 100 |
| "Worked on websites." | 33.3 | 66.7 |
| The same three times, or with a phone number | 33.3 | 66.7 |
| One strong job, one vague | 50 | 83.3 |
| The same strong sentence in three jobs | 44.4 | 100 |
| "The company doubled its revenue." | 0 | 66.7 |
| Only a template ("Increased [metric] by XX%") | no result | no described work |

These are numbers **within the category**. There is no Resume Strength score.

## Advice

Each finding has rule, category, state, place, explanation, reason, advice, limit, and whether it counts. The advice texts are fixed in the policy. They name what could be added and never contain a figure, a
technology or a ready sentence. Better, individual advice belongs to phase 9.2.

## To activate ACH-002

New statements by another author, frozen first; then changes; one run; a new policy version.
