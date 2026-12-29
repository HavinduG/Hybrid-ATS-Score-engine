# Limits of the evidence interpretation (step 8.7A)

Matching configuration 1.5.0. Synthetic statements, labels written by the AI assistant, no human review.

## How it reads

`matching/clauses.py` cuts the sentence into clauses and asks, for the clause with the skill: who is the
subject, what is done to the skill, is it negated, is it only planned, learned or seen. The combination
gives the reading (own practice, own statement, others' work, passive, training, planned, denied …). The
sentence lists of 1.4.0 stay below it. A clause that fits nothing is `insufficient_information`.
Uncertain wording is reported as unclear; nothing in the result says that a candidate is dishonest.
A skill the candidate only claims stays "claimed", described work is "shown".

## Results

| Set | 1.4.0 right | 1.5.0 right | Status of the set |
|---|---|---|---|
| dev batch 2, first run | - | 38 of 59 (64%) | unseen at that time |
| val batch 2, first run | - | 32 of 43 (74%) | unseen at that time |
| dev2, first run | 28 of 50 (56%) | 34 of 50 (68%) | unseen at that time |
| dev / val / dev2 after tuning | - | 136/141, 88/93, 49/50 | exposed, too optimistic |
| **test, one run** | **47 of 96 (49.0%)** | **71 of 96 (74.0%, interval 64.4–81.7)** | frozen |

| On the frozen test | Target | 1.4.0 | 1.5.0 | Interval 1.5.0 |
|---|---|---|---|---|
| Confirmed, precision | 97 | 53.2 (25/47) | **80.6 (29/36)** | 65.0–90.3 |
| Confirmed, recall | 92 | 65.8 (25/38) | **76.3 (29/38)** | 60.8–87.0 |
| Denial, precision | 98 | 84.6 (11/13) | **93.8 (15/16)** | 71.7–98.9 |
| Denial, recall | 98 | 64.7 (11/17) | **88.2 (15/17)** | 65.7–96.7 |
| False confirmations | - | 22 | **7** | |
| False downgrades | - | 13 | **9** | |
| Left open (24 expected) | - | 26 | 32 | |

**No target for confirmations or denials is met.** Three unseen batches and the test agree: about
two thirds to three quarters of new wording is read correctly.

## What is still read wrongly

| Kind | Example from the test | Reading |
|---|---|---|
| Work around a tool, not with it | "Rented the hall for the yearly Docker meetup" | confirmed |
| The skill names a product or thing | "Carried SolidWorks prints to the workshop" | confirmed |
| Looking something up | "Looked up my sales figures in Power BI" | confirmed |
| Help in the background | "Was guided by a senior analyst while changing a few SQL queries" | confirmed, partial expected |
| A tool that was not there | "as Jenkins was not available to us" | confirmed |
| Figures of speech | "Java has paid my rent since 2014", "Excel holds few surprises for me" | left open |
| No person named | "Sixty pump parts drawn in SolidWorks and sent to the workshop" | left open |
| Plan without a planning word | "Signed up for an SQL course that starts in May" | partial |

A false confirmation is worse than an open status, because it raises the score.
Verbs do not say whether the tool was used: *rented*, *found*, *carried* look like own work to a rule.

## Compared with a parser

spaCy 3.x with the installed `en_core_web_sm`, same rules on its dependency tree, reading only:

| Set | Rules 1.4.0 | Clauses 1.5.0 | spaCy |
|---|---|---|---|
| dev | 64 of 132, 67 wrongly own | 125, 6 | 79, 24 |
| val | 35 of 88, 53 | 79, 4 | 54, 16 |
| **test (unseen)** | 42 of 92, 50 | **67, 9** | 49, 21 |
| Time per statement | 0.05 ms | 0.25 ms | 5.2 ms |

The parse tree gives no measurable benefit, so no dependency was added. This compares one simple use of
spaCy, not everything a trained model could do.

## What must not be concluded

* The numbers are for statements the author invented. Real CVs contain other wording and other errors.
* More phrases for the sentences above would raise this test and prove nothing.
* The next real gain needs human-labelled statements from real CVs, see
  [REMAINING_ERROR_BACKLOG.md](REMAINING_ERROR_BACKLOG.md).
