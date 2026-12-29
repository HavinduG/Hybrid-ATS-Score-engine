# resume_strength_math_v1: reference cases for the Resume Strength arithmetic

Written on 2026-12-29, **before** the code. The decisions are invented to test arithmetic. They are **no analysis of a CV**, and a number in
this file is no Resume Strength Score of anyone.

Weights: achievements 0.30, compatibility 0.25, language 0.20, completeness 0.15, evidence 0.10, shared equally by the scored rules of a category:

| Category | Scored rules | Weight of one rule |
|---|---|---|
| Achievements (ACH) | 3 | 0.10 |
| Language (LNG) | 3 | 0.0666… |
| Completeness (CNT) | 8; 7 if CNT-003 (education) does not apply | 0.01875; 0.0214… |
| Evidence (EVD) | 2 | 0.05 |

Default of a case: profile `student_graduate`, language `en`, every scored rule met, compatibility complete with 100. `decisions` lists what differs:
`met`, `unmet`, `unknown`, `na`, `missing` (no decision at all), or a measured share. `compatibility`: `cause: state` with equal weights, `others: n` more
criteria that are met; or `prerequisite`, `unread_page`, `unavailable`.
Expected: `value`, `status`, `bounds`, `coverage`, `known` (bounds of the known part, if criteria may be missing).

**Correction on the same day, after the first run:** six cases (R04, R12, R13, R20, R21, R24) named a rule by the wrong ID, because the catalogue had not yet settled which
rules are scored (`RS-LNG-004` and not `003`; `RS-EVD-003` and not `002`). Only the IDs were changed. No expected number was changed.
