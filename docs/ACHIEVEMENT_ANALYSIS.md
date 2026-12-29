# Achievement analysis

Phase 9.1B. How the engine reads what a CV says its owner did. Everything found is **self-reported**; nothing is verified, and nothing is said about the person's worth or fit.
English only, local, no model, no network, no job description.

## Parts

| Part | File | Task |
|---|---|---|
| Figures | [quantities.py](../src/ats_engine/achievements/quantities.py) | numbers that say something about work, exactly as written |
| Reader | [reader.py](../src/ats_engine/achievements/reader.py) | one statement: activity, whose, result |
| Assessor | [assessor.py](../src/ats_engine/achievements/assessor.py) | whole CV: selects statements, decides the rules |
| Models | [resume_strength.py](../src/ats_engine/domain/resume_strength.py) | `DescribedStatement`, `StatedQuantity`, `CategoryAssessment` |
| Category result | [resume_strength.py](../src/ats_engine/scoring/resume_strength.py) | `assess_category`: one category with the shared arithmetic |

Reused: evidence eligibility (8.3) for every question of visibility, the word classes of the clause reading (8.7A) for denial, wishes, learning and people, sentence and line splitting, date
recognition. `read_clauses` itself answers a different question ("what did the person do with *this skill*"), so it is not called for whole statements; section "Comparison" of the
[evaluation](IMPACT_EVALUATION.md) shows what it can do alone.

## What one statement yields

| Field | Values |
|---|---|
| `span`, `record_id`, `section` | where it stands and to which job or project it belongs |
| `activity` | concrete, vague, none, unclear |
| `contribution` | own, assisted, team, others, not_done, none, unclear |
| `outcome` | qualitative, quantified, intended, none, unclear |
| `action`, `object`, `outcome_at` | places of the words that decided it |
| `quantities` | kind, values as written, unit as written, place, whether it belongs to a result |
| `reasons` | codes, below |
| `excluded` | NOT_ELIGIBLE, VISIBILITY_UNKNOWN, REPEATED, TEMPLATE |

Only positions are stored, never the text. Completed deliverables are read as results ("introduced", "launched"); there is no separate field for them.

| Code | Meaning |
|---|---|
| FIRST_PERSON, WITHOUT_SUBJECT, OWN_THING, OWN_CAUSE | own work: "I …", "Built …", "My design …", "… after I changed …" |
| DUTY, NAMED_ACT | "Responsible for …", "Reconciliation of …" |
| TEAM_WITHOUT_OWN_PART, PASSIVE_WITHOUT_PERSON | "We …", "The archive was moved" |
| SOMEBODY_ELSE, DESCRIBES_A_PERSON, CREDENTIAL, NO_ACTIVITY | no activity of the person |
| PLANNED, EXPECTED, DENIED, LEARNING, ONLY_PRESENT | not done, or only attended |
| NAMES_AN_OBJECT, ONLY_EMPTY_WORDS, TOO_LITTLE_TO_PICTURE, ACTION_NOT_NAMED | why it is concrete or vague |
| RESULT_IN_WORDS, RESULT_WITH_FIGURE, COUNTED_WORK, LEVEL_HELD, BEFORE_AND_AFTER | what stated the result |
| ONLY_A_PURPOSE, CLAIM_WITHOUT_CONTENT, NO_RESULT_STATED | why there is none |
| TEMPLATE, ADDRESSED_TO_SOFTWARE | placeholder or instruction; no evidence |
| NOT_UNDERSTOOD | open: neither credit nor fault |

## Definitions

* **Concrete**: an activity and an object a reader can picture. A verb alone is not enough ("Developed innovative solutions"). A list of verbs is not enough. An unusual verb is fine: the words of a trade are
  open, only general words ("tasks", "various") are listed.
* **Own**: "I", a statement without a subject, or help for somebody. Passive wording is no fault; without a person it stays open.
* **Result**: something changed, something was finished or put into use, or finished pieces of work were counted. No number is needed. No result: purposes ("to reduce"), duties, plans, expected effects, sizes of
  teams or sites, people cared for.
* **Figures**: percentage, before and after, money, time, count. Left out: dates, years, phone numbers, versions, identifiers, rooms, grades, ages, salaries, notice periods. A number alone is
  never a result. "£1.2 million" is stored as 1.2 with the unit "£ million"; a missing baseline or unit stays missing.

## From statements to rules

* Read: jobs, placements, voluntary work, projects. Awards, publications and bullets under education can show a result or an own part, but are no entry of their own. The summary is not read: a claim there describes no
  work.
* A line broken by the page width is joined; sentences are split.
* Text that may not count is taken out before reading. If its visibility is not known, the statement stays open.
* The same statement a second time is not read again.

Rules, credit and activation: [ACHIEVEMENT_RULE_ACTIVATION.md](ACHIEVEMENT_RULE_ACTIVATION.md).

## Limits

* Closed word classes find most wordings, not all. Unusual results are missed ("The tax office accepted every return I filed"); they stay open.
* A heading or label in the middle of a job can be read as a duty (seen with a salary line).
* Causes are not checked. "After I moved the till, queues fell" is taken as written.
* A sentence that follows ("The department used it") is read alone, so its subject counts as somebody else.
* Text copied from a job description cannot be recognised here, because this score never sees one.
