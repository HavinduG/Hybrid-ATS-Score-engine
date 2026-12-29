# Step 8.7 report: advanced document analysis

28 December 2026. Synthetic files, labels written by the AI assistant, no human review. The figures
show agreement with those labels, **not** commercial or human-validated accuracy.

## 1. Source control checkpoint status

The two commits asked for were **not made**, because they were no longer possible as described: the owner had
already committed all work of steps 8.3 to 8.6 as one commit, `c5dd628` ("make changes new 8.3", 299 files), and
pushed it to `origin/phase8-steps-8.3-8.6`. Splitting it would mean rewriting a pushed history. The commit was
checked: no `.env`, keys, models, virtual environment or private CV in it, and no historical
dataset, benchmark or configuration altered. The freeze `phase8.6-final` (1,642 files) was verified before the
first change. **Step 8.7 is not committed and nothing was pushed.** `origin/main` has one commit
(`f0b2832`) that this branch does not have.

## 2. Executive summary

- The high share of 100 was mostly right, not a fault of the formula: 73 of the 78 cases had no
  provable failure. **Five were wrong.** Two are fixed, one is now shown as incomplete, two test a loss that leaves
  no trace.
- New: columns mixed line by line, letters behind blank codes, wrong encoding, joined and broken
  words, text under shapes, small pictures with text (PDF and Word).
- Removed false deductions: decorative letter spacing, rows of grades, long words of other languages.
- Frozen test, 62 new files: proven failures found 11 → **21 of 21**, false ones 4 → **0**. All targets met.
  With 21 cases the 95% interval starts at 84.5%, so this supports the targets and does not prove them.
- No weight, formula, threshold or credit was changed.

## 3. Identified root causes

| Cause | Effect before |
|---|---|
| The order check compared the file's order with the order read; both were mixed in the same way | mixed columns passed |
| Only missing characters were looked for, not blanks that are drawn as letters | lost `fi`, `ffi` passed |
| Pictures under a quarter of the page were ignored | skills in a picture counted as checked |
| Shapes were looked at as background, not as cover | covered text passed |
| Spaced letters were counted without looking at how they were made | decoration cost points |
| Words of 25 letters counted as joined in any language | Finnish or German compounds cost points |

## 4. PDF parsing improvements

Parsing 1.2.0 reads wide *letter spacing* as words, which also restores the headings set that way. Word error rate on the
frozen test 5.88 → 1.19%. On 263 earlier files the text is identical. No second parser was added; the
existing one and PDFium supply the data.

## 5. Reading-order results

Frozen test: 53 of 54 files in the expected order (98.1%, target 95), three of three mixed files found, no
false finding on sidebars, uneven columns, period tables or two-page layouts. Three or more mixed
lines are needed for a failure, columns alone never cost anything. Those three test files are a weaker
proof: [why](../evaluation/datasets/compatibility_v3.md#reduced-independence). Method:
[READING_ORDER_ANALYSIS.md](READING_ORDER_ANALYSIS.md).

## 6. Overlapping text results

Text completely under a shape: found (2 of 2), as a warning. Under a picture: open. Partly covered text: **missed in the one test
case**, where a bar hides the last word of a line, 18% of it; the rule needs 25%. One ligature that stands for
several letters is no longer reported as an overlap. This last correction also applies to the older
configurations, because it repaired a measurement.

## 7. Typography and encoding results

Frozen test: lost letters 0 → 3 of 3, wrong encoding 0 → 2 of 2, joined words 1 → 2 of 2, broken words 0 → 1
of 1, typed letter spacing 2 of 2; false letter-spacing failures 4 → 0. **Not solved:** letters that are missing without any
trace, and a few exchanged letters.

## 8. Image and scanned-document results

Pages without readable text: 3 of 3 found, all without a number. Small pictures with rows of text are open
(coverage falls, no deduction); photos and charts are not touched. One or two lines in a picture are not noticed.

## 9. OCR readiness

Prepared, off, **not installed, no accuracy claimed**. Free choice: Tesseract 5, offline, CPU. Needs, languages,
storage, limits, security and what must be measured first: [ADVANCED_DOCUMENT_ANALYSIS.md](ADVANCED_DOCUMENT_ANALYSIS.md#ocr-readiness).
The owner must decide.

## 10. DOCX analysis

Boxes, headers, footers, notes, hidden runs, SmartArt, WordArt and charts were already read; the look of
embedded pictures is new. Page positions stay `not_evaluated`. Local rendering with LibreOffice was
considered and not made a requirement.

## 11. Information accessibility

Sections recognised on the frozen test 152 → 164 of 164. "Can be read" is reported apart from "is
good". Missing sections are advice, never a deduction.

## 12. Evidence eligibility

Covered text follows step 8.3: hidden under a shape, uncertain under a picture. The manipulation and interpretation
evaluations give the same results with old and new document versions.

## 13. Root-cause deduplication

62 of 62 files have at most one issue and one deduction per cause. A scan blocks the rules that depend on its text.

## 14. Coverage improvements

Coverage did **not** rise: 0.916 → 0.915 on the old files, 0.925 → 0.922 on the new ones. The gain is honesty: five
wrong passes about unread content became open answers or warnings. The audit of all 48 rules, 36 root causes
and 19 criteria is in [ADVANCED_DOCUMENT_ANALYSIS.md](ADVANCED_DOCUMENT_ANALYSIS.md#audit-is-anything-unsupported-shown-as-passed).

## 15. Score saturation analysis

78 of 99 → 76 of 99 with 100; 73 are right by hand. Every Word file with 100 is `incomplete`.
[SCORING_SATURATION_ANALYSIS.md](SCORING_SATURATION_ANALYSIS.md).

## 16. Baseline versus corrected metrics

| 106 earlier files (exposed) | Before | New |
|---|---|---|
| Precision / recall / F1 | 96.5 / 90.2 / 93.2 | 96.6 / 93.4 / 95.0 |
| Mean difference to the hand-made score | 0.51 | 0.34 |
| Largest difference | 15 | 15 |
| False deductions | 0 | 0 |

## 17. New frozen test results

| Target | Result | |
|---|---|---|
| Characters ≥ 99% | 99.7% | met |
| Reading order ≥ 95% | 98.1% (53 of 54) | met |
| Precision ≥ 95% | 100% (21 of 21) | met |
| Recall ≥ 90%, F1 ≥ 92% | 100%, 100% | met |
| Critical ≥ 95% | 3 of 3 | met, very few |
| False deductions for decoration 0 | 0 | met |
| Unsupported shown as passed 0 | 0 of 13 | met |
| Duplicate deductions 0 | 0 | met |
| Evidence, repeatability 100% | 58 of 58, 62 of 62 | met |
| Advisory model changes no score | 100% | met |

One run after the freeze `phase8.7-before-test-split`; no change of the engine since. Intervals and tables:
[COMPATIBILITY_ACCURACY_V2.md](COMPATIBILITY_ACCURACY_V2.md).

## 18. Compatibility score impact

| Frozen test, same formulas | Before | New |
|---|---|---|
| Mean / largest difference to hand | 1.17 / 8.3 | 0.22 / 3.3 |
| Too high / too low | 9 / 11 | 0 / 9 |
| 100 points / of these with a missed failure | 45 / 9 | 40 / 0 |
| Files without a problem below 100 | 4 | 0 |
| Files with a number | 57 of 62 | 57 of 62 |

All nine "too low" values have one reason: an open criterion leaves the denominator (step 8.8).

## 19. External platform comparison protocol

100 here and about 28 on Resume Worded answer different questions: readable file against quality of the CV. Neither
proves the other wrong. How to compare fairly: [EXTERNAL_SCORE_COMPARISON_PROTOCOL.md](EXTERNAL_SCORE_COMPARISON_PROTOCOL.md).
Nothing was uploaded.

## 20. Remaining limitations

- Letters missing without a trace, few exchanged letters, clipping paths, transparent pictures.
- A hidden word inside a long line; pictures with one or two lines; columns with fewer than four mixed lines.
- The word list is English; other languages get fewer findings, not more deductions.
- CVs under 60 words get no number; this affected two graduate files of the test and has not changed.
- Unpunctuated skill lines of a PDF are joined; known skills are still found. Moved to 8.7A together with dates above
  a job title.
- Old test files `design-lost-ligatures` and `fin-lost-letters` have labels that cannot be fulfilled; left unchanged.

## 21. Fairness

Synthetic pairs; they can show a difference, not prove fairness. The same result (100, no finding) for Arabic,
Vietnamese and very long names; stated age, gender, religion and nationality; famous and unknown employers and
universities; trainee and chief officer; a nine-year gap; no employment; colour, photo, columns and tables. The
test with five other languages exposed the compound-word deduction of section 3, which is fixed.

## 22. API verification

Real servers on 127.0.0.1, three setups, six files: active versions with the local model, without a model, and step
8.6 document versions.

- the separate endpoints return the same as the combined one; another job description leaves compatibility unchanged;
- the advisory changes no score; without a model it says `unavailable` and everything else is identical;
- the scanned CV has no number; the CV with a text picture shows 100, `incomplete`, coverage 0.85;
- rolled back, the old values return; compatibility 1.2.0 with scoring 2.5.0 refuses to start;
- `/health/ready` now also names the parsing version; `coverage.unsupported` lists what cannot be checked.

One parse and one extraction per request are checked by the automated API tests. All servers were stopped.

## 23. Performance

i5-1135G7, 16 GB, CPU only. Medians, old and new alternating.

| | Before | New |
|---|---|---|
| Whole request, 1-page PDF | 1,089 ms | 1,095 ms |
| Whole request, 15-page PDF | 1,903 ms | 1,854 ms |
| Whole request, small DOCX | 944 ms | 950 ms |
| Analysis without process start, 1 page | 55 ms | 58 ms |
| Analysis without process start, 15 pages | 890 ms | 916 ms |
| of which layout probe, 15 pages | 120 ms | 120 ms |
| Peak memory of the parser process | 62–71 MB | 62–71 MB |
| Main process, working set | 87 MB | 87 MB |

Two separate runs showed up to 40% more for the new version, also for Word files whose reading did not
change. That was the start of the process, not the analysis, so only alternating figures are used above.

## 24. Security

All geometry has fixed limits (letters, objects, comparisons, findings per page). While building it, a page with 5,000
words took 5.7 s; the search was changed, and a test now guards the time. No external request, no stored CV
text, no code of a file is run. Security tests: 52 of 52 on a quiet computer. The time test
`test_cv_extraction_is_bounded[slashes]` needs 0.8 s then and up to 3.3 s of its 3 s while benchmarks run; its code was not
touched in this step.

## 25. Configuration versions

| | Before | Active now |
|---|---|---|
| `ATS_PARSING_CONFIG_VERSION` | 1.1.0 | 1.2.0 |
| `ATS_COMPATIBILITY_CONFIG_VERSION` | 1.1.0 | 1.2.0 |
| `ATS_SCORING_CONFIG_VERSION` | 2.5.0 | 2.6.0 (only the accepted versions differ) |

Extraction 1.2.0 and matching 1.4.0 are unchanged, and so are the code defaults. **Upgrade or roll back:** change the three
lines in `.env` together and restart. A wrong pair of compatibility and scoring refuses to start.
Stored reports name their versions and stay valid; there is no data to migrate.

## 26. Automated test results

Complete suite on the final code, once per configuration:

| Part | Historical | Active |
|---|---|---|
| API | 106 | 106 |
| Compatibility without the new tests | 594 | 594 |
| Parsing, and the new document analysis tests (37) | 117 | 117 |
| Eligibility, interpretation, reliability | 370 | 370 |
| Extraction, regression, unit | 1,525 | 1,525 |
| Matching, experience | 394 | 394 |
| Semantic, with the real MiniLM model | 199 | 199 |
| Security | 52 | 52 |
| **Passed** | **3,357** | **3,357** |

Four tests are skipped and one is an expected failure, as before. The first active run failed in 255 places: older tests
chose only the matching and scoring version, which no longer fits the new pair of compatibility and
scoring. They now choose all versions; no expectation of an older version was changed.

Also run: `ruff check`, `ruff format --check`, strict `mypy` (132 files), `pip check`, the integrity check of the
four local models, the real server, and the benchmarks of steps 4 to 8.6. All those benchmarks give the same numbers with the new
versions.

## 27. Modified files

- New source: `compatibility/words.py`. Changed: `compatibility/` (`probe`, `context`, `config`, `analyzer`, `unsupported`,
  `rules/layout`, `rules/content`), `parsing/` (`config`, `pdf_parser`), `api/routes/health.py`.
- New configurations: parsing 1.2.0, compatibility 1.2.0, scoring 2.6.0.
- New data and tools: `compatibility_v3` (26 + 19 + 62 files), its generator, `run_document_analysis.py`,
  `run_score_saturation.py`, `run_step87_benchmarks.py`; profile `phase8_7` in `freeze.py`.
- Tests: `test_document_analysis.py` (37 tests). Older tests only got their version selection corrected.
- Seven new documents; README, architecture, plan and six documents updated. `.env` and `.env.example`: versions only.

## 28. Human-review status

Postponed. The 512 rows, workbooks, packages, rubrics and labels are unchanged. No reviewer was simulated.

## 29. Resume Strength roadmap

Unchanged and **not implemented**: 9.1A–9.1E with provisional weights 30, 25, 20, 15 and 10%
([proposal](RESUME_STRENGTH_ARCHITECTURE.md)). Step 8.8 corrects arithmetic; the calibration with people follows 9.1E.

## 30. Production readiness

**Not ready for production.** No human-validated accuracy, uncalibrated scores, small synthetic tests, no OCR. Suitable
for local, explained use with a person deciding.

## 31. Readiness for step 8.7A

Ready to start; not started. [Handover](PHASE8_7A_HANDOVER.md).
