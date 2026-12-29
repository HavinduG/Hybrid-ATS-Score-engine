# Remaining errors, by effect on the assessment (after step 8.7A)

Sizes are from the frozen synthetic test of `reliability_v2` unless noted. The sentences named here are
exposed: a fix must be measured on new wording.

| # | Problem | Component | Size | Effect on status and score | Proposal | Uncertainty |
|---|---|---|---|---|---|---|
| 1 | False confirmations: work around a tool read as use | `matching/clauses.py` | 7 of 36 confirmations | a missing skill counts as present; about +20 points of the category with five skills | human-labelled statements first; then a list of verbs that show use, everything else open | how often real CVs say this |
| 2 | Conditions read as unconditional without a warning | `extraction/jd_clauses.py` | 5 of 17, 4 of them as required; those 4 were open statements before this step | a requirement that may not apply counts, −20 points in the same example, may appear as a mandatory gap | flag every requirement whose sentence has an unexplained rest; costs coverage | how much coverage it costs |
| 3 | Unknown headings | `jd_clauses.py`, headings | 18 of 19 priority errors | `unspecified` instead of required or preferred; weight changes, no mandatory gap reported | classify by the list below the heading, or ask the user in the interface | |
| 4 | Education layouts and states | `education.py` | 5 of 7 degrees not fully right (one label is doubtful), no gain in this step | missing or unknown degree; no wrong completion was seen on this test | rewrite around one field per part (degree, field, school, state) | only 7 examples |
| 5 | False downgrades | `matching/clauses.py` | 9 of 38 | an existing skill is left open; coverage falls, the number is unchanged or missing | same data as 1 | |
| 6 | Requirements in running prose | `jd_clauses.py` | 12 of 76 not extracted, all reported as unresolved | missing in the score, visible to the user | after 2 and 3 | |
| 7 | Groups and compound lists | `jd_statements.py` | 6 of 15 lists incomplete | mostly a consequence of 3 (wrong priority of a right group) | with 3 | |
| 8 | Names the taxonomy does not know | taxonomy | VMware, Sage, SPSS, cash handling | dropped from a list; "two of Sage, Xero, QuickBooks" asks for both others and is too strict | keep the unknown name as an open member of the group | |
| 9 | Employment layouts | `employment.py` | 2 of 11 records | missing years | with real layouts | |
| 10 | References between sentences | `jd_clauses.py` | "SAP. This one is a must for the Colombo store" | condition or priority of the first sentence is lost | needs reading across sentences | |
| 11 | "HTML/CSS" read as alternatives | `jd_statements.py` | dev only | one of two is enough: too lenient | list of pairs that belong together | |
| 12 | Credentials the reader does not know | `certifications.py` | dev2 | missing certificate | taxonomy of credentials | |

## Recommended order

1. **Human-labelled data** (items 1, 2, 5): 200 to 300 statements and 40 adverts from real, consented or
   public documents, two reviewers. More synthetic tuning shows gains that new wording does not confirm:
   98% on tuned sentences, 74% on new ones.
2. **Item 2** with the safe default. It can be done without human data, because it only opens
   requirements and never confirms any.
3. Items 3, 4 and 8.

The product should let the user correct the priority and the condition of each requirement before scoring.
That solves 2, 3 and 6 for the user without better rules. It belongs to the frontend, not to this step.
