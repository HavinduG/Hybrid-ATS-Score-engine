# scoring_math_v1: reference cases for the arithmetic of scoring algorithm 3.0.0

Written on 2026-12-29, **before** the formula was implemented. The numbers were worked out from the
category weights (job match 0.40, 0.30, 0.10, 0.10, 0.10; compatibility 0.30, 0.25, 0.20, 0.15, 0.10); the
calculation stands beside each case. Each case is a list of decided criteria, so no error of extraction
or matching can enter. They test arithmetic. They say nothing about accuracy on real documents.

`criteria`: `category | weight in the category | state | points`. States: `met`, `unmet`, a credit such as `0.5`,
`open`, `unsupported`, `not_evaluated`, `conditional` (nobody knows if it applies), `na`, `open 0.25-0.75` (a
narrower range of possible credit). `points` is the expected part of the value; `-` if there is no value.

| Field | Meaning |
|---|---|
| `value`, `meaning` | headline number and what it is: `complete_score`, `documented_minimum`, `withheld` |
| `bounds` | lowest and highest possible score over the whole inventory; `none` if they cannot be given |
| `known` | the same over the known part only, when requirements or pages may be missing |
| `evaluated_only` | diagnostic: average of what was evaluated (the headline of algorithm 2.2.0) |

`texts` are whole job descriptions scored against the CV of tests/matching/test_job_match_score.py.
