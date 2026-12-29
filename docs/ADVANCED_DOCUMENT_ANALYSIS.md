# Advanced document analysis (step 8.7)

What the engine can see in a PDF or Word file since parsing 1.2.0 and compatibility 1.2.0, what a
finding means, and what stays unknown. Reading order: [READING_ORDER_ANALYSIS.md](READING_ORDER_ANALYSIS.md).
Results: [COMPATIBILITY_ACCURACY_V2.md](COMPATIBILITY_ACCURACY_V2.md).

## Decision rule

| What was seen | Outcome | Effect on the score |
|---|---|---|
| Text lost, changed, mixed or not read, with proof | `fail` | the criterion of its root cause gets 0 |
| A sign, or a risk for other software | `warning` | none |
| Something is there but cannot be judged | `unknown` | the criterion is open: coverage falls, nothing is deducted |
| Cannot be checked in this file type | `not_evaluated` | open |

No rule, root cause, weight or formula was added or changed. Existing rules see more.

## What is new

| Rule | New since 1.2.0 | Not counted |
|---|---|---|
| ORD-003 mixed columns | columns stored line by line that were read as one line | tables, periods, skill grids, separated columns |
| TYP-001 lost letters | a glyph is drawn but its code is a blank or no character (typical for `fi`, `ffi`) | correct ligatures; fonts where every blank has a visible box |
| TYP-002 wrong encoding | most words have no vowel and common English words are missing | other languages (their words have vowels), abbreviations |
| TYP-003 spaced letters | wide letters set by the *spacing option* are read as words again | grades (`A B A A`), licence classes; typed blanks still fail |
| TYP-004 missing spaces | letter sequences made of several known words, at least 3 | names such as PowerPoint, compounds |
| TYP-006 broken words | known words in two pieces, at least 3 | pairs that are words themselves |
| HID-001 hidden text | text completely under a filled shape; under a picture: `unknown` | transparent markers, thin lines, scans with a text layer |
| LYT-003 overlap | text partly under a filled shape | one ligature that stands for several letters (was a false warning) |
| GRA-001 unread pictures | small pictures (from 1% of the page) in PDF **and Word** with rows like text: `unknown` | photos, charts, logos |

Text covered by shapes is judged as in the [evidence eligibility](EVIDENCE_ELIGIBILITY.md) of step 8.3:
hidden under a shape, uncertain under a picture. Hidden skills earn nothing in Job Match either way.

## Root causes

One cause gives one issue and at most one deduction, however many rules or places show it. An issue
carries rule ids, `root_cause_id`, category, page and area, outcome, explanation, scoring eligibility
and a recommended action. Text broken by one cause is not also counted as another: for example a page that is a
scan blocks the rules about its text.

## Word files

Read: body, tables, headers, footers, text boxes, footnotes and endnotes, hidden runs, SmartArt, charts, WordArt, the
number of columns, and now the look of embedded pictures.

Not known: where anything stands on the page. Page breaks, overlaps and page edges are decided by the
program that shows the file, so they are `not_evaluated`, and a Word file rarely reaches full
coverage. Rendering with a local LibreOffice would answer this (free, offline, roughly 1 GB on disk, a new
large process that parses untrusted files). It was looked at and **not** made a requirement; fonts missing on the
computer would also shift lines and create false findings.

## Accessible information is not quality

The engine reports whether names, sections, dates and contact data can be *read* (`information`,
`characteristics.sections`). It does not say whether they are good, complete or suitable. A missing
section is advice. It is never a deduction, so a graduate without employment is not penalised.

## Pictures and scans

- A page that is a scan fails `scanned_pages`. If all pages are scans there is **no number**, but the
  status `insufficient_information`.
- A small picture with rows of text is open. The engine cannot know whether it is a certificate or
  something the text already says.
- One or two lines in a picture (an address, a logo) are not noticed.

## OCR readiness

OCR is prepared (`parsing/ocr.py`, off by default) and **not installed**. No accuracy has been measured and none is claimed.

| Question | Answer |
|---|---|
| Free and offline | Tesseract 5 (Apache-2.0). The Python package `pytesseract` is already here; the program is missing. Setup: [OCR_SETUP_WINDOWS.md](OCR_SETUP_WINDOWS.md) |
| Alternatives | EasyOCR and PaddleOCR (Apache-2.0): larger, need downloaded neural models. Windows' own OCR: offline, but bound to Windows |
| Languages | one data file per language, chosen with `ATS_OCR_LANGUAGE`; each language must be measured separately |
| CPU and memory | CPU is enough. Plan for seconds per page; not measured here |
| Storage | program and language data on the local disk, no model in the repository |
| Limits already in place | separate process, `ATS_OCR_MAX_PAGES` 10, `ATS_OCR_TIMEOUT_SECONDS` 60 per document, hard timeout of the parser |
| Security | a further program that reads untrusted pictures: keep it updated, keep the process separate |
| To measure first | character and word error rate, recall of names, dates and contact data, per category of `parsing_v2/ocr`, on at least one frozen set |
| What changes in the score | nothing by itself: OCR-001 stays a warning until the error rate is known |

Decision needed from the owner: may Tesseract be installed?

## Audit: is anything unsupported shown as passed?

All 48 rules, 36 root causes and 19 scored criteria were gone through.

| Case | Before | Since 1.2.0 |
|---|---|---|
| Small pictures with text (GRA-001) | passed | `unknown`, criterion open |
| Text completely under a shape (HID-001) | passed | warning |
| Text under a picture (HID-001) | passed | `unknown` |
| Columns stored line by line (ORD-003) | passed, with an open check | found; shorter halves are a stated limit of the rule |
| Page edge, overlap in Word (LYT-002, LYT-003) | `not_evaluated` | unchanged, correct |
| Pages that are scans | `fail` or `unknown` | unchanged, correct |

Four rules still give `pass` **with an entry in `open_checks`**: TYP-001 (letters missing without a trace), HID-001, LYT-002
and LYT-003 (text under a later picture or cut by a clipping path). The API shows this limit in the rule and in
`coverage.unsupported`; the score counts the criterion as checked. That is a decision: otherwise no PDF
at all could be fully covered. Whether it should lower the coverage belongs to step 8.8.

## Limits

- Letters that are missing without a glyph leave no trace. Two old test files are of this kind; they pass and are still
  counted as missed.
- Exchanged letters are only noticed if most of the text is affected.
- Clipping paths inside a page and transparency of pictures are not evaluated.
- The word list is English. In other languages TYP-002, TYP-004 and TYP-006 find less; they do not
  deduct more.
