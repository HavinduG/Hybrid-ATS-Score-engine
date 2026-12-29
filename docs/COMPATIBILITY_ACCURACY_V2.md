# Accuracy of the document analysis, version 2 (step 8.7)

All files are **synthetic**. The AI assistant that wrote the rules also wrote the files and the labels, and
no person has checked them. The figures say whether the engine finds what was built into a file. They are
**not** human-validated or commercial accuracy.

"Before" is parsing 1.1.0 + compatibility 1.1.0, "new" is 1.2.0 + 1.2.0. Brackets are 95% Wilson
intervals. Data: [compatibility_v3](../evaluation/datasets/compatibility_v3.md). Raw results:
`evaluation/benchmarks/compatibility_v3/`.

## Frozen test split: 62 files, one run

Frozen as `phase8.7-before-test-split` (1,761 files). Nothing was changed after the run.

### Findings

| Measure | Before | New | Target | |
|---|---|---|---|---|
| Precision of proven failures | 11 of 15, 73.3% | 21 of 21, 100% [84.5–100] | 95% | met |
| Recall of proven failures | 11 of 21, 52.4% | 21 of 21, 100% [84.5–100] | 90% | met |
| F1 of proven failures | 61.1% | 100% | 92% | met |
| Critical problems found | 3 of 3 | 3 of 3 [43.8–100] | 95% | met, very few cases |
| All findings, warnings included: precision / recall | 68.2 / 53.6% | 100 / 96.4% (27 of 28) | – | |
| Files with a false deduction | 4 | 0 | 0 | met |
| Unread content shown as passed (answers to 13 questions) | 5 wrong | 0 wrong | 0 | met |
| More than one deduction for one cause | 0 of 62 | 0 of 62 | 0 | met |
| Evidence that matches the text | 58 of 58 | 58 of 58 | 100% | met |
| Same result when repeated | 62 of 62 | 62 of 62 | 100% | met |

**How far this carries.** With 21 cases the interval begins at 84.5%. The run agrees with the targets but does not
prove them for other files. Most kinds of failure appear only one to three times. The author of the
rules also chose the failures, so unknown kinds are missing by nature.

**The one miss:** `devops-part-covered`. A coloured bar hides the last word of a line, about 18% of it. The
warning needs 25%. No score is affected. It was left as it is, because tuning on the test would spoil
it. The share should be replaced by whole hidden words later.

### Reading (measured apart from findings)

41 files whose text is meant to be readable.

| Measure | Before | New | Target |
|---|---|---|---|
| Expected characters found | 99.7% (28,769 of 28,851) | 99.7% [99.6–99.8] | 99%, met |
| Character error rate, extra text counted too | 1.96% | 1.37% | – |
| Word error rate | 5.88% | 1.19% | – |
| Mean completeness | 99.1% | 99.8% | – |
| Files in the expected order | 52 of 54, 96.3% | 53 of 54, 98.1% [90.2–99.7] | 95%, met |
| Sections recognised | 152 of 164, 92.7% | 164 of 164 | – |

The remaining character errors are mostly text that was hidden on purpose: the engine reads it and
reports it. The file not in the expected order is a Word file whose header text comes at another place
than the label says (1 of 10,349 pairs).

### Kinds of failure

| Failure | Files | Before | New |
|---|---|---|---|
| Columns mixed | 3 | 0 | 3 (*) |
| Letters lost behind a blank code | 3 | 0 | 3 |
| Wrong encoding | 2 | 0 | 2 |
| Words without spaces | 2 | 1 | 2 |
| Words in pieces | 1 | 0 | 1 |
| Typed letter spacing | 2 | 2 | 2 |
| Doubled text, footnotes, SmartArt/WordArt, scanned page | 5 | 5 | 5 |
| No readable text at all | 3 | 3 | 3 |
| Hidden text (warning) | 4 | 2 | 4 |
| Partly covered text (warning) | 1 | 0 | 0 |

(*) Reduced independence: the rule was extended for justified columns while these files were drawn, before any
run. See the dataset description.

## Development and validation (used while working)

| | Development, 26 files | Validation, 19 files |
|---|---|---|
| Proven failures found, before → new | 2 → 7 of 7 | 2 → 4 of 4 |
| False failures, before → new | 2 → 0 | 1 → 0 |
| Right answers about unread content | 7 → 13 of 13 | 5 → 8 of 8 |
| Expected characters found | 99.8% | 99.9% |
| Files in the expected order | 24 of 24 | 17 of 18 |

## Earlier sets (exposed)

106 files of the earlier compatibility sets: precision 96.5 → 96.6%, recall 90.2 → 93.4%, F1 93.2 → 95.0%; no false
deduction before or after. 4 problems remain missed. Two of them are test files in which letters are
missing in the file itself without any sign: `design-lost-ligatures` and `fin-lost-letters`. No
program can see that from the file alone; these labels test something that is not there.

263 parsing files: the text is **identical** under both versions. One file changed its result:
`doc-062` of the review set really has mixed columns, which is now found.

All benchmarks of steps 4 to 8.6 (extraction, matching, reliability, confirmation, interpretation, manipulation) give
the same numbers with the new versions.

## False alarm found by the fairness tests

Three long Finnish or German compounds counted as "words without spaces" and cost points, in all versions so far.
Since compatibility 1.2.0 such words stay `unknown` unless common English words stand in them.
