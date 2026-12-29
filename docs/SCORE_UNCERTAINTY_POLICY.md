# When a score is shown, and what it means

Step 8.8A, scoring policy 3.0.0. Formulas: [SCORING_MATHEMATICS_V3.md](SCORING_MATHEMATICS_V3.md).

## States

| `status` | `value_meaning` | `value` | `bounds` | Meaning |
|---|---|---|---|---|
| `computed` | `complete_score` | yes | equal to the value | every applicable criterion known to the engine was evaluated |
| `incomplete` | `documented_minimum` | yes, the minimum | yes | some criteria are open; the result lies between the bounds |
| `insufficient_information` | `withheld` | null | only if coverage alone is the reason | too little was evaluated, a prerequisite is missing, or the list of criteria is incomplete |
| `unavailable` | `withheld` | null | null | nothing to calculate with, such as an unreadable file |
| `not_applicable` | `withheld` | null | null | no job description, or no criterion applies |

A missing value is never 0. A documented minimum must be shown as "at least 66.7", not as "66.7".

## Reasons for uncertainty

| Reason | Treatment |
|---|---|
| Criterion open (level cannot be verified, check not supported for this file type) | counts with its lowest credit in the value and its highest in the upper bound |
| Condition not decided | the same; bounds cover both "applies" and "does not apply" |
| Requirement read with unexplained words (`incompletely_read`) | the requirement stays open, warning `SCO-106` |
| Statement of the job description or page not read | `inventory.established: false`; no value, no bounds, only `known_part_bounds` |
| Coverage below 50% | no value; the bounds stay, because they are still correct |
| CV with fewer than 60 words | no value (prerequisite of the compatibility score) |

`established: true` means only that the engine knows of nothing missing. A line that extraction misreads without noticing is not seen.

## Bounds are not confidence intervals

They answer "what if every *known* open criterion were decided in the worst or best way?" They contain no probability, and
errors of parsing, extraction and matching can put the true result outside them.

## The two thresholds

Both were reviewed and **kept unchanged**, because there is no data that supports another number.

| Threshold | Why it exists | Known limits |
|---|---|---|
| 50% coverage | a number about less than half of the weight is easily misread | not calibrated; 49.9% and 50% differ in display, not in quality; weaker reason than before, since the value is now a true minimum. Still useful: with everything else open the minimum would be a low number that looks like a bad result |
| 60 words | structure rules need some text | not calibrated; short graduate CVs (47 words in two test files) get no compatibility score; counts words, not usefulness |

The threshold is a display rule. It never changes a calculation, and the reason is always in the result.

## Conditions that were read as unconditional

Step 8.7A left five test conditions that extraction read as ordinary requirements without a warning, four of them a regression:

| Statement | Requirement state in 8.7A | Now |
|---|---|---|
| Budgeting for any department that has no controller of its own | decided | open |
| Power BI once the reporting project begins | decided | open |
| Infection control (nurses in the surgical unit only) | decided | open |
| Moodle, except at our Kandy campus | decided | open |
| MATLAB, though only a few of our projects use it | decided | open |

The rule contains none of these words. Extraction already reports words that ended up in no requirement. If such words stand in
the clause of a requirement, they may limit it, so it is not decided (`partly_read_statement: unresolved`).

**These five sentences were known when the rule was written. That they pass is a corrected regression, not new held-out accuracy.**

* Cost: on 395 synthetic job descriptions with 5,416 requirements it opens 20 more requirements: 6 are really limited, about 14 are ordinary.
  All 14 are in job descriptions whose value is withheld anyway, because words are unread.
* All requirements of the same clause are opened, also those the condition does not mean.
* Not detected: a limiting sentence that stands alone ("This applies to the Kandy office"), a condition whose words were assigned
  to the requirement as if they were part of it, a condition in a heading, and anything extraction drops without a report.

## What a user interface should do

1. Read `value_meaning` first. 2. Show "at least X, at most Y" for a minimum. 3. Show the reasons, not an empty circle, if the value is withheld.
4. Let the person correct requirements and answer conditions (`applicability`) and score again. 5. Never sort or reject people by these numbers.
