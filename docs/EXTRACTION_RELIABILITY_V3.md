# Extraction reliability, version 3 (step 8.7A)

Extraction configuration 1.3.0. Synthetic adverts and CVs, labels written by the AI assistant that
also wrote the rules, no human review. The results do not measure accuracy on real documents.

## What changed

| Area | 1.2.0 | 1.3.0 |
|---|---|---|
| Conditions | a list of phrases | the sentence is cut into clauses; a clause that starts with *if, unless, once, where, for … only, depending on, except* and similar is the condition. Its words are kept |
| Priority | heading names | also the wording of the statement ("nice touch", "cannot do without") and requirement sentences that look like headings |
| Compound lists | joined names | alternatives inside a list stay a nested group; a shared head or tail word is given to each part |
| PDF skill lines | joined | the line breaks in `raw_text` separate the entries; stored positions do not move |
| Employment | title, employer, dates on one or two lines | also dates above the title, four-line entries, one line per job, several roles with one employer |
| Education | completion from the degree word | "started", "awaiting result", "left", "Level N" are read; a start alone gives `unknown`, never completed |
| Certificates | a noun such as "certificate" | also known credentials inside a sentence; booked, expired and in-progress states |
| Requirement ids | position (`req-002`) | content (`req-390c853f3752`), see below |

Code: `extraction/jd_clauses.py` (new), `jd_statements.py`, `segments.py`, `employment.py`,
`education.py`, `cv_corrections.py`, `certifications.py`. Version 1.2.0 gives the same output as before.

## Requirement ids

The id is a hash of what the requirement asks, its words and its condition.

* The same statement keeps its id when lines are added, removed or moved.
* A changed condition gives another id, so an old answer cannot be applied to it.
* Two identical statements get the suffix `-2`.
* `applicability` accepts `{}` and ids of conditional requirements of this advert. Unknown ids, ids of
  unconditional requirements, old position ids, lists and broken JSON get a 422 that names the problem.
* The ids are part of `POST /api/v1/jobs/extract` and of every job match response.

An advert fingerprint was considered and left out: the id already changes with the content it belongs to.
Clients that stored `req-002` must fetch the ids again. With extraction 1.2.0 the old ids return.

## Results

Counts are right / extra / missed. `test` is the frozen split: read once, never tuned against.

| Measure | Target | dev after tuning | val after tuning | **test 1.2.0** | **test 1.3.0** |
|---|---|---|---|---|---|
| Requirements | F1 95 | 84/0/1 | 54/0/0 | 51/2/25, F1 79.1 | **64/2/12, F1 90.1** |
| Conditions | P 95, R 95 | 25/0/1 | all | 4/0/13, P 100 R 23.5 | **7/1/10, P 87.5 R 41.2** |
| Priority, macro-F1 | 95 | 84 of 84 | all | 24 of 51, 41.9 | **45 of 64, 57.9** |
| Groups | F1 95 | all | all | 6/6/9, F1 44.4 | **9/5/6, F1 62.1** |
| Compound lists complete | 98 | 12 of 12 | all | 6 of 15 (40.0) | **9 of 15 (60.0)** |
| Employment records | 95 | all | all | 8/1/3, F1 80.0 | **9/0/2, F1 90.0** |
| Education | F1 95 | all | all | 2/4/5, F1 30.8 | **2/4/5, F1 30.8** |
| Certificates | F1 95 | all | all | 5/0/0 | **5/0/0, F1 100** |
| Skills of PDF skill lines | - | all | all | 13 of 13 | **13 of 13** |

Wilson 95% intervals on test, 1.3.0: requirement recall 74.4–90.7, condition recall 21.6–64.0,
priority 58.2–80.1, education recall 8.2–64.1, employment recall 52.3–94.9, certificates 56.6–100.

**Only the certificate target is met, on five certificates. All other targets are missed.**
The gap between dev/val and test shows that the rules fit the wording they were written against. The
older exposed split `extraction_v2` test went from F1 95.6 to 98.7; that number is exposed as well.

## Conditions on the frozen test

| Outcome | 1.2.0 | 1.3.0 |
|---|---|---|
| Read as conditional | 4 | 8 (one with incomplete words) |
| Requirement not extracted, statement reported as open | 9 | 4 |
| **Read as unconditional without a warning** | 4 (3 as required) | **5 (4 as required)** |

The rule "a condition never silently becomes an unconditional requirement" is **not** met. Five
wordings got through:

| Wording | Why |
|---|---|
| "Budgeting for any department that has no controller of its own" | *for* + a noun that is no known scope |
| "Power BI once the reporting project begins" | *once* directly after the name was not taken as a limit |
| "Infection control (nurses in the surgical unit only)" | a scope in brackets |
| "Moodle, except at our Kandy campus" | *except* + place |
| "MATLAB, though only a few of our projects use it" | a statement of frequency, no conditional word |

**Four of the five are worse than before.** 1.2.0 did not extract Budgeting, Power BI, Infection control
and MATLAB and reported their statements as open; 1.3.0 extracts them, misses the condition and lists
them as mandatory. The other way round, 1.3.0 reads the condition of PHP, Kotlin and Photoshop, which 1.2.0 took
as unconditional; Moodle is wrong in both. These wordings are now exposed; a fix needs another new split.

## Other misses on the frozen test

* **Headings** cause 18 of 19 priority errors, 15 of them unknown headings: "What we expect of you", "Would round off your
  profile", "Sweeteners", "Things we like". Unknown headings give `unspecified`, never `required`.
* The headings "Not a must" and "Good but not needed" (3 errors) are read as `not_required` instead of preferred.
* **Running prose**: "Our stack is Java and Spring Boot, and you should be fluent in both". All 12
  missed requirements belong to statements that the response lists as unresolved.
* **Education**: a degree inside a sentence ("Accountant who finished a BSc …") is not found; "thesis still to
  be handed in" gives `unknown` instead of ongoing; "Bachelor of Engineering, Mechanical Engineering, …" takes
  the subject as the school; "abandoned after one semester" stays in the name of the university. One of the five
  is probably an error of the label: "Higher National Diploma" was labelled `diploma`, the engine says
  `higher_diploma`. The label stays as it was frozen. Seven degrees only, but this step brought no gain here.
* **Employment**: two jobs of one CV written as "Accountant, Orchard Foods Ltd, 2016 to date", with commas only.

## Speed

Long hostile input made the first version of the condition reader quadratic (24,000 characters of "if"
took over 60 s). The search is now limited to 400 characters around a requirement (under 3 s).

A second quadratic case was already in the older versions: a line of 48,000 characters with commas only
("Python, SQL, …") took minutes. Each separator now looks at most 2,000 characters ahead, and only the first 200
separators of a statement are used: 3.6 s, more on a busy computer, and the time grows in proportion to the length.
The limit was added after the frozen run. 537 adverts from the datasets give the same output with and without it, in 1.2.0
and in 1.3.0, and the frozen test gives the same numbers. The longest of them has 1,184 characters, so this only shows that
normal adverts are unaffected. In a single statement of more than 2,000 characters or 200 separators, words such as
"is a plus" far behind a skill can now be overlooked, also with the older configurations.
