# Evaluation of the achievements rules

Phase 9.1B, 29 December 2026. **Synthetic text only.** Statements, labels, CVs and code have the same author (an AI assistant). The test split was unseen by the rules, but it is **not independent**, and this
is no accuracy on real CVs. No person has reviewed it.

## Data

[achievements_v1](../evaluation/datasets/achievements_v1/README.md)

| Split | Statements | CVs (PDF, DOCX) | Use |
|---|---|---|---|
| dev | 120 | 4 | tuned against |
| val | 60 | 4 | tuned against after a first look (7 of 60 statements had an error then) |
| dev2, dev3 | 50 + 50 | – | written after the first version, as new wording to learn from; labels not frozen |
| **test** | **130** | **10** | frozen by hash before the code, run once |
| pairs | 22 | – | controlled changes; also seen during development |

Order: labels and limits frozen → code → freeze `phase9.1b-before-test` (1,816 files) → one run → [test.json](../evaluation/benchmarks/achievements_v1/test.json).

**Two changes after the run**, neither prompted by a test sentence: the message for files with almost no text, and a bug that a new unit test found (in "12 March 2019" the 12 was kept as an amount). Dev,
val and test were read again afterwards: every answer, CV and pair is identical to the saved first result.

**One slip, undone:** during development two labels of `val` were changed to fit the output. They were set back to the frozen bytes (hash checked) and the code was changed instead. `test` was not involved.

## Frozen test

| Rule | Precision | 95% interval | Recall | 95% interval | F1 | False confirmations | Missed | Target 95 / 95 |
|---|---|---|---|---|---|---|---|---|
| Concrete activity | 84/87 = 96.6% | 90.3–98.8 | 84/84 = 100% | 95.6–100 | 98.2 | 3 | 0 | reached |
| Own contribution | 102/103 = 99.0% | 94.7–99.8 | 102/102 = 100% | 96.4–100 | 99.5 | 1 | 0 | reached |
| **Stated result** | 46/46 = 100% | 92.3–100 | **46/49 = 93.9%** | 83.5–97.9 | 96.8 | 0 | 3 | **missed (recall)** |
| – in words | – | – | 27/28 = 96.4% | 82.3–99.4 | – | – | 1 | – |
| – with a figure | – | – | 19/21 = 90.5% | 71.1–97.3 | – | – | 2 | – |
| Figures | 32/33 = 97.0% | 84.7–99.5 | 32/34 = 94.1% | 80.9–98.4 | 95.5 | 1 | 2 | reached (F1) |

The intervals of precision reach below 95% for all rules: the sample is too small to prove 95%. No abstention occurred on this split.

| Zero criteria | Result |
|---|---|
| Result credit from unrelated numbers | 0 of 6 statements |
| Credit for other people's results | 0 of 6 |
| Invented figures | 0 |
| Credit for hidden text | 0 |
| Credit for repetition | 0 (pairs, tests) |
| Evidence that points to real, visible text | 37 of 37 |
| Same answer twice | 10 of 10 CVs |
| Control pairs | 22 of 22 |

**A judgement to check:** a salary line ("Salary expectation 52,000 …") was wrongly read as a concrete own activity. Its number earned nothing, and the line gets the same credit without digits, so the frozen
criterion counts as met and the error is in the precision above. Read more strictly ("a line with an unrelated number gets no credit at all"), ACH-001 and ACH-003 would miss it.

### All errors

| Kind | Cases |
|---|---|
| Vague, read as concrete | "Gave good patient care at all times", "Did whatever was needed" |
| No activity, read as own duty | the salary line |
| Result missed | "Closed the open mail relay …"; "saw the click rate fall by 31%"; "Translated 15 user manuals" ("15 user" was taken for people) |
| Figures | "two weeks" taken in addition; 31 and "a class of 28" missed |

### Whole CVs

29 of 30 decisions right (83.3–99.4). The one error: "The department used it for the summer term" was not joined with the project before it, so the result stayed open. The minimum was 33 points of the category too low.

## Comparison

A: verbs and number patterns of the extraction. B: the clause reading of step 8.7A alone. C: this phase. All on the frozen test.

| | A | B | C |
|---|---|---|---|
| Concrete activity P / R / F1 | 70.6 / 42.9 / 53.3 | 77.6 / 70.2 / 73.8 | 96.6 / 100 / 98.2 |
| Own contribution P / R / F1 | 80.8 / 41.2 / 54.5 | 94.8 / 71.6 / 81.6 | 99.0 / 100 / 99.5 |
| Result P / R / F1 | 50.0 / 8.2 / 14.0 | cannot answer | 100 / 93.9 / 96.8 |
| Figures F1 | 33.3 | cannot answer | 95.5 |
| False confirmations (activity, own, result) | 15, 10, 4 | 17, 4, – | 3, 1, 0 |
| Missed (activity, own, result) | 48, 60, 45 | 25, 29, 49 | 0, 0, 3 |
| No answer | 0 | 28 of 130 | 0 |
| Credit for other people's results | 1 | 0 | 0 |
| Time per statement | 0.07 ms | 0.16 ms | 0.27 ms |

A and B were built for other questions, so this shows that new code was needed, not that they are bad.

### Reading errors and scoring errors apart

The labels were put through the same rules and arithmetic as the readings: 26 made-up CVs of five test statements each ([measures_test.json](../evaluation/benchmarks/achievements_v1/measures_test.json)).

| | A | B | C |
|---|---|---|---|
| Error of the certain minimum, mean, in points of the category | 16.0 | 3.2 | 0.0 |
| CVs too high / too low | 1 / 12 | 1 / 4 | 0 / 0 |

* The arithmetic with correct readings agrees with a formula written separately in all 26 cases. So errors come from reading.
* 0.0 for C is flattering: one good statement fills an entry and hides an error beside it, and the missed results do not count, because ACH-002 is open.
* B comes close for the two counted rules. The new reader is needed for vague wording, results and figures.

### By career and occupation

Recall on the test split, by group (1 to 8 statements per occupation, so this can only show gross unfairness):

| | Activity | Own part | Result |
|---|---|---|---|
| Every occupation and career level | all found | all found | – |
| Experienced | 61/61 | 67/67 | 40/42 |
| Junior | 10/10 | 17/17 | 1/1 |
| Graduate and student | 6/6 | 9/9 | 2/2 |
| Freelancer | 3/3 | 4/4 | 1/2 |
| Volunteer | 3/3 | 4/4 | 2/2 |
| Career changer | 1/1 | 1/1 | – |
| **Security** | 4/4 | 5/5 | **0/2** |

Both results of the security statements were missed, a further reason to keep ACH-002 open.

## Speed and memory

Core i5-1135G7, 16 GB, Windows, processor only, mains power. Analysis alone, after parsing and extraction.

| | Median | 95% | Largest |
|---|---|---|---|
| One statement | 0.19 ms | 0.30 ms | 2.2 ms |
| CV with 4 jobs, 20 statements | 6.8 ms | 14.1 ms | 17.5 ms |
| CV with 25 jobs, 300 statements | 105 ms | 133 ms | 134 ms |

Peak of Python memory for the long CV, parsing included: 3.6 MB. Limits: 600 characters per statement, 1,000 statements per CV. Hostile text of repeated words took at most 8 ms per statement.

## Repeat

```
python evaluation/tools/run_achievement_evaluation.py val
python evaluation/tools/measure_achievements.py val
```

`--save` never replaces a file. A changed analyser needs a **new** test split: this one is now known.
