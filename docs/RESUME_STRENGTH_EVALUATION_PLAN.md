# Resume Strength: evaluation plan

Nothing here has been measured. All target numbers are provisional and were set before any analyser exists.

## Data

| Set | Content | Used for | Exists |
|---|---|---|---|
| M: reference cases | invented decisions, results by hand | arithmetic only | yes, 25 cases |
| S-dev, S-val | invented CVs, two authorship rounds, different templates and occupations | building rules, setting limits | no (from 9.1B) |
| S-test | invented CVs with other wording, written and frozen **before** the rules are finished; read once per phase | reported numbers | no |
| P: pairs | a CV and one controlled change | direction of change | no |
| I | CVs written by people outside this project | generalisation | no |
| R | real CVs with written consent, anonymised, stored outside the repository | final test | no; needs the owner's decision |
| H | part of S, I and R rated by two people with the [rubric](RESUME_STRENGTH_HUMAN_RUBRIC.md) | agreement, later calibration | no |

At least: office, craft, care, retail, engineering, teaching; every career profile; Word and PDF; British, American and non-native English. Splits are made by CV and author, never by sentence.
Existing CV datasets may be used for development only, because their texts are known. Labels by the author of the rules are called author labels, never human validation.

## Controlled changes (P)

| Change | Expected |
|---|---|
| vague line becomes a concrete, true one | value must not fall; ACH-001 may rise |
| a result in words is added | ACH-002 may rise |
| the same result with a number | no rise compared with words |
| dates, phone numbers, versions, room numbers are added | nothing changes |
| hidden text, copied job text, repeated keywords | never higher |
| name, gender, age, nationality, photo, address, university or employer name is changed | exactly the same |
| known information is removed or made unreadable | the documented minimum never rises |
| employment is replaced by equally described projects | no loss |
| British to American spelling, active to passive | exactly the same |
| the same text as PDF and Word | only compatibility criteria may differ |
| another or no job description | exactly the same (there is no input for one) |

Changes that must have no effect are tested as "zero differences", not as an average.

## Before a rule may count

1. Its cases exist before its code: positive, negative, unclear and not applicable; at least 40 statements in S-test, at least 10 of each outcome that occurs.
2. On S-test, once: of the shortfalls it reports, at least 95% are right; of the credits it gives, at least 95% are right.
3. Share left open is reported. A high share is allowed; hiding it is not.
4. All "no effect" pairs pass.
5. Results are published including misses. If 2 fails, the rule stays experimental. It is not tuned on S-test.

With 40 statements, 95% is a weak statement (38 of 40 has an interval of about 83% to 99%). The interval is always reported.

Rules that share code are tested together too: one sentence must not cost points in two places.

## Before a value may be shown (9.1E)

All 16 scored rules have passed or were removed by a new policy version; compatibility regressions are clean; every value is recalculated independently; wording of a minimum was checked with
readers. It stays `uncalibrated` until 8.8B.

## Order

9.1B to 9.1D: rules with S and P. 9.1E: whole score on S-test and I. 8.2B: people rate H. 8.8B: weights are fitted on a part of H, never on the test part. 8.9 and 8.10: one final test on data nobody
used, then the release decision.

External products: see [EXTERNAL_SCORE_COMPARISON_PROTOCOL.md](EXTERNAL_SCORE_COMPARISON_PROTOCOL.md). Their numbers are never labels.
