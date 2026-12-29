# Why so many files get 100

Step 8.7. ATS Compatibility answers one question: can software read this file? It says nothing about
wording, results or fit for a job. Data: 106 synthetic files of the earlier compatibility sets, 99 of them with a
score. Tool: `evaluation/tools/run_score_saturation.py`; results: `evaluation/benchmarks/compatibility_v3/step87_saturation/`.

## The 78 of 99

| Reason for 100 | Before | New | Is 100 right? |
|---|---|---|---|
| No problem was built into the file | 45 | 45 | yes |
| Only a risk (pale text, a text box, …) | 28 | 28 | yes by the rules: risks are shown and never deducted |
| **A real failure was missed** | **5** | **3** | **no** |
| Sum | 78 (78.8%) | 76 (76.8%) | 73 would be right by the hand-written labels |

Most of the high share is therefore a property of the **test files and of the question**: nearly three
quarters of them have no failure that prevents reading. It is not a general generosity of the formula. A
binary criterion gives full credit when nothing was found, and most criteria cannot fail in a plain file.

### The five missed failures

| File | Failure | New |
|---|---|---|
| `research-stored-line-by-line`, `fin-stored-line-by-line` | columns mixed | found, 91.667, equal to the hand-made value |
| `fin-skills-as-picture` | skills only in a picture | still 100, but now `incomplete`, coverage 0.85 instead of 1.0 |
| `design-lost-ligatures`, `fin-lost-letters` | letters missing without a trace | cannot be seen; the label describes something the file does not contain |

## 100 that is not complete

37 of the 78 (now 38 of 76) are marked `incomplete`: part of the file could not be checked.

| | Before | New |
|---|---|---|
| PDF, everything checked | 41 | 38 |
| PDF, something open | 18 | 19 |
| Word, something open | 19 | 19 |

- **Every** Word file with 100 is incomplete, because page edges and overlaps need rendering.
- Open criteria behind a 100: overlap 23, page edge 20, scanned pages 10, others at most 2.
- Coverage of these files: 1.0 in 38, about 0.9 in 8, 0.8 in 14, 0.7 in 14, 0.6 in 2.

So a 100 must always be shown with its status, coverage and bounds. The API returns all three.

## Difference to the hand-made values

| | Before | New |
|---|---|---|
| Mean difference | 0.51 | 0.34 |
| Largest | 15.0 | 15.0 |
| Too high / too low | 5 / 8 | 3 / 8 |
| Mean score | 97.97 | 97.80 |
| Mean coverage | 0.916 | 0.915 |
| False deductions | 0 | 0 |

New frozen test split (62 files): 45 → 40 files with 100 (41 by hand), of which 9 → 0 had a missed failure; mean
difference 1.17 → 0.22; largest 8.3 → 3.3; too high 9 → 0, too low 11 → 9.

## What was not done

No weight, credit, threshold or formula was changed, and no point was taken away to make high scores
rarer. Scores fell only where a failure is proven in the file.

## For step 8.8: arithmetic, not detection

1. **An open criterion leaves the denominator.** A proven failure then weighs more: a Word file with a lost
   footnote gets 86.667 instead of 90. That is the cause of all "too low" values of the new test split.
2. **Full credit in the checked part shows as 100**, even when only 60–70% was checked. The value is right for
   that part, the impression is not.
3. **Failures count little.** One criterion is worth 2.9 to 15 points. Mixed columns, which can ruin a CV
   for software, cost 8.3. Whether that is right is a question of policy and needs people.
4. **CVs under 60 words get no number**, which affects graduates first.
