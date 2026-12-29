# Handover to step 8.7A

Step 8.7A has **not** been started. This is what it starts from. Results: [PHASE8_7_REPORT.md](PHASE8_7_REPORT.md).

## State

| Part | Value |
|---|---|
| Active versions (`.env`) | parsing 1.2.0, extraction 1.2.0, matching 1.4.0, compatibility 1.2.0, scoring 2.6.0 |
| Code defaults (historical) | parsing 1.1.0, extraction 1.0.0, matching 1.1.0, compatibility 1.1.0, scoring 2.2.0 |
| Rollback of step 8.7 | parsing 1.1.0, compatibility 1.1.0, scoring 2.5.0, **all three together** |
| Freezes | `phase8.7-before-test-split`, `phase8.7-final` (`freeze.py verify NAME --config 1.2.0 --profile phase8_7`) |
| Data | `evaluation/datasets/compatibility_v3`; its test split is now **exposed** |
| Source control | steps 8.3–8.6 are commit `c5dd628`, already pushed by the owner; step 8.7 is **not committed** |

## Extraction problems (the content of 8.7A)

| # | Problem | Known size or example |
|---|---|---|
| 1 | **Conditions are missed.** A missed one becomes an unconditional requirement, possibly a mandatory one. First in line | 4 of 10 found on the 8.5 test split |
| 2 | Preferred headings the reader does not know | "Extras", "Could-haves", "What would impress us" → `unspecified` |
| 3 | Paragraphs without headings | partly read; the rest is reported as open |
| 4 | Lists of compound skills | "Word" and other short names inside a list |
| 5 | Logical grouping of alternatives | groups 92.7% on the 8.5 test split |
| 6 | Education wording | "Working towards a Diploma"; "Civil Engineering, Bachelor of Engineering, …" |
| 7 | Certificates and registrations | credentials in a sentence without the word certificate |
| 8 | Applicability ids are positions | a stale map can hit another conditional requirement; closing it changes the API |
| 9 | **Skill lines of a PDF are joined** (moved here from 8.7) | `Python, SQL, Docker` / `AutoCAD` / `Project management` become one line. Known skills are still found; unknown ones lose their limits |
| 10 | Dates **above** a job title without duties, or employer, title, dates and place on four lines (moved here from 8.7) | the date of the next job is lost |

Item 1 needs a safe default first: wording that looks conditional but cannot be read must leave the
requirement open, never confirm it as unconditional.

Item 9 needs no change of the parser: `raw_text` of a block keeps the line breaks. Changing
`normalized_text` instead would move every stored position and all evidence.

## Found in step 8.7, for step 8.8 (scoring mathematics)

| Finding | Example |
|---|---|
| An open criterion leaves the denominator, so a proven failure weighs more when something else is open | a Word file with a lost footnote: 86.667 instead of 90 |
| 100 may mean "nothing found in the part that could be checked" | 14 of the 40 files with 100 on the new test are `incomplete` |
| A CV with fewer than 60 words gets no number | two graduate CVs with 47 words. This affects people at the start of their career more than others |

## Must stay true

* Do not edit released configurations, datasets, labels, freezes or result folders.
* `run_matching_benchmark.py` without `--label` **overwrites** the historical result.
* Measure new rules on a new split. Run the older benchmarks *before* freezing.
* MiniLM stays advisory. Nothing is downloaded. Reviewers are never simulated.
* OCR is not installed. Installing Tesseract needs the owner's consent.
