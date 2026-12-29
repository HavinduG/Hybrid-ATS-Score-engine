# `compatibility_v3`: document analysis set of step 8.7

107 synthetic files of fictional people, made by `evaluation/tools/generate_document_analysis_dataset.py` and
`document_analysis_test_split.py`. The author of the engine also wrote the files and labels, and
nobody else has reviewed them (`author: agent`, `human_reviewed: false`).

| Folder | Files | Use |
|---|---|---|
| `development` | 26 | while working |
| `validation` | 19 | check between changes |
| `test` | 62 (50 PDF, 12 Word) | one run after the freeze `phase8.7-before-test-split`; exposed since then |

* `test` has ten people and occupations that are not in the other splits: graduate, career changer, software, DevOps, finance,
  administration, sales, nursing, civil engineering, logistics. Other fonts, layouts and texts; some files are printed by Edge.
* Labels say what was put into a file and what must be readable. No label was made with the engine. The generator checks for
  every file that the intended defect is really there. All test pages were looked at as pictures before the run.
* Generation is deterministic: the same command gives the same bytes.

## Reduced independence

While the three test files with columns stored line by line were drawn, it became clear that fully
justified columns have no wide space between them. The rule was extended for that **in general, with its own unit
test, before any engine run on these files**. The files did not change. These three files are therefore
a weaker proof than the rest.
