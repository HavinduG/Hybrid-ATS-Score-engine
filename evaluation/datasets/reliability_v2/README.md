# reliability_v2: extraction and evidence reading for step 8.7A

Synthetic. Written and labelled by the author of the rules (an AI assistant). No other person has
reviewed the labels, and no real CV or advert is in it. Results say whether the rules read wording of
this kind; they do not measure accuracy on real documents.

| Split | Adverts | CVs | Evidence lines | Pairs | Use |
|---|---|---|---|---|---|
| dev | 10 | 6 | 141 | 3 | read and tuned against (the last 59 evidence lines were a second, first unseen batch) |
| val | 8 | 5 | 93 | 2 | read and tuned against (the last 43 evidence lines likewise) |
| dev2 | 6 | 4 | 50 | - | a third batch, unseen when first run, then tuned against |
| test | 12 | 6 | 96 | 4 | frozen: run once after the record `phase8.7a-before-test-split` |

`*_jobs.txt` and `*_cvs.txt` use the format of `extraction_v2` plus two labels for CVs:

| Label | Meaning |
|---|---|
| `=J title \| employer \| start \| end` | an employment record (`YYYY` or `YYYY-MM`, `now`, `-`) |
| `=K a; b` | the skills that the skill line above it lists |

`*_evidence.txt`: `family | place | requirement | expected status | statement`. The statement is put
into one place of a small CV and matched against that one requirement.
`*_pairs.txt`: an advert, the same requirements in a plain reference form with their expected status,
and a CV. The reference score is that of the reference requirements with the expected statuses.

## Conventions

* The status follows docs/HUMAN_ANNOTATION_RUBRIC.md. Other people's work, contact without use and
  unclear wording are `insufficient_information`; a denial, a plan and an exam that is only booked
  are `not_evidenced`; help, learning and unfinished studies are `partial`.
* A name that the skill list does not know is labelled `other`.
* A condition is labelled with its words; the priority is that of the statement without it.
* `test_*` was written from fresh wording before any version of the engine read it. Its skill names
  were checked against the taxonomy, and its plain reference forms against the reader, because the
  runner needs both; no advert, CV or statement of it was read by the engine before the freeze.

## Corrected labels

dev: three (group with Negotiation, on-site group, planned MSc). dev2, after its first run: names that
the taxonomy spells differently or does not know, one group label, one forgotten duration, and two
plans that were labelled `insufficient_information` against the convention above. The first results are
in docs/PHASE8_7A_REPORT.md with the labels as they were.

## Criteria, fixed before the test run

Requirement, group, employment, education and certificate F1 of at least 95%; priority macro-F1 95%;
conditions: precision and recall 95%; compound lists 98%; confirmed evidence: precision 97%, recall
92%; denials: precision and recall 98%; valid evidence spans and repeatability 100%. A condition with
the right requirement but without its words counts as missed. Intervals are Wilson 95%. The engine is
not changed after the run; a missed target is reported.
