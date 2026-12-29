# Step 8.7A report: extraction and matching reliability

28 December 2026. Synthetic adverts, CVs and statements; labels written by the AI assistant that also wrote
the rules; no human review. The figures show agreement with those labels, **not** real-world accuracy.

## 1. Source control status

Step 8.7 was committed as approved: `12c7fab` on `phase8-steps-8.3-8.6`. **Step 8.7A is not committed. Nothing was
pushed**, no history was rewritten. `grep.exe.stackdump` in the project folder is a crash note of a search tool, not part of this step.

## 2. Executive summary

- The reading of conditions, priorities, lists, jobs and evidence is clearly better than in 8.7, but **most targets
  are missed**. On the frozen test only certificates (5 of 5) and the integrity targets are met.
- Requirement F1 79.1 → **90.1%** (target 95). Evidence read correctly 49.0 → **74.0%**. False confirmations 22 → **7** of 96.
- **The first aim is not reached:** 5 of 17 conditions still become unconditional without a warning, 4 of
  them as mandatory. In those 4 the new version is worse: before, the statement was reported as open.
- Tuned examples reach 95 to 100%, new wording about 74%. More synthetic tuning is not worthwhile; human-labelled
  data is the next step.
- Requirement ids are now made from the content, so an old answer cannot hit another requirement.
- No weight, formula, threshold or credit was changed.

## 3. Consolidated error inventory

| Problem | Component | Frequency before | Effect | Done | Left |
|---|---|---|---|---|---|
| Evidence of others read as own, wrong confirmations | `matching/safeguards.py` | 49 false confirmations on the 8.4 test, precision 80.5% | +20 points of the category with five skills | clause reading | 7 on the new test |
| Conditions missed | `jd_statements.py` | 4 of 10 found (8.5) | unconditional, maybe mandatory; −20 points | clause reading | recall 41% |
| Existing evidence not accepted | `safeguards.py` | 64 false downgrades (8.4) | −20 points or open | clause reading | 9 |
| Unknown headings | headings | priority macro-F1 88 (8.5) | wrong weight, mean error 1.3 points, at most 7.2 | priority from wording | 18 errors |
| Alternatives, compound lists | `jd_statements.py` | groups F1 92.7 (8.5) | too strict or too lenient | nested groups | 6 of 15 lists |
| Joined PDF skill lines | `skills.py` | any multi-line skill block | unknown names lost their limits | line breaks used | none seen |
| Dates above titles, four-line jobs | `employment.py` | 98 of 99 (8.6) | missing years | new layouts | comma-only lines |
| Degrees and certificates | `education.py`, `certifications.py` | F1 86.7 and 87.0 (8.5) | missing or wrong state | new states | education not improved |
| Position ids | `jd_extractor.py` | every edited advert | answer applied to the wrong requirement | content ids | none known |

Full list by priority: [REMAINING_ERROR_BACKLOG.md](REMAINING_ERROR_BACKLOG.md).

## 4. Conditional requirement results

Frozen test: precision 4/4 → **7/8 (87.5%)**, recall 4/17 → **7/17 (41.2%, interval 21.6–64.0)**. Target 95 and 95: **missed**.
Of 17 conditions: 8 conditional (one with incomplete words), 4 not extracted but reported as open, **5 silently
unconditional**. The wording, priority, condition text, place and state are kept for those that are found, and an open
condition is never decided by the engine. [Details](EXTRACTION_RELIABILITY_V3.md#conditions-on-the-frozen-test).

## 5. Priority classification results

24 of 51 → **45 of 64** right, macro-F1 41.9 → **57.9%** (target 95, **missed**). No preferred requirement became
required. 18 of the 19 errors come from headings, 15 of them unknown to the reader.

## 6. Compound requirement results

Complete lists 6 → **9 of 15** (60%, target 98), groups F1 44.4 → **62.1%** (target 95): **missed**. Most wrong groups
have the right members and the wrong priority, because of the heading.

## 7. PDF skill-list improvements

`Python, SQL, Docker` / `AutoCAD` / `Project management` in a PDF stay separate entries. Skills of skill lines 13 of 13
(before also 13 of 13). The parser and the stored positions are unchanged.

## 8. Employment extraction improvements

New: dates above the title, title, employer, place and dates on four lines, several roles with one employer. Frozen test F1 80.0 →
**90.0%** (9 of 11, no wrong record; target 95 **missed**). The interval arithmetic of 8.6 is untouched: its test went from 98 to 99 of 99.

## 9. Education and certification improvements

Certificates 5 of 5 (target met, very small number; also right before). Education **not improved: F1 30.8%** before and after, 2 of 7 degrees, one
label doubtful. A degree that only started is now `unknown`, never completed. Foreign degrees are not declared equal.

## 10. Generalized evidence interpretation results

| Frozen test, 96 statements | Target | 1.4.0 | 1.5.0 |
|---|---|---|---|
| Right status | - | 47 (49.0%) | **71 (74.0%)** |
| Confirmed: precision, recall | 97, 92 | 53.2, 65.8 | **80.6, 76.3** (missed) |
| Denial: precision, recall | 98, 98 | 84.6, 64.7 | **93.8, 88.2** (missed) |
| False confirmations, false downgrades | - | 22, 13 | **7, 9** |

The installed spaCy parser was compared: 49 of 92 against 67 of 92 for the clause rules, 20 times slower. No dependency
or model was added. Limits: [EVIDENCE_INTERPRETATION_LIMITATIONS.md](EVIDENCE_INTERPRETATION_LIMITATIONS.md).

## 11. Applicability identifier reliability

`req-390c853f3752` instead of `req-002`: same statement, same id at any position; other condition, other id. Checked on the running
server: `{}` works; unknown ids, ids without a condition, lists, broken JSON and values other than `true`/`false` get 422 with a reason.
**Clients that stored old ids must fetch them again.** Extraction 1.2.0 keeps the old ids.

## 12. Baseline versus improved results

| Mode (frozen test) | Extraction | Matching | Evidence right | Pairs that agree with the reference score |
|---|---|---|---|---|
| A | 1.2.0 | 1.4.0 | 47 of 96 | 1 of 4 |
| B | 1.3.0 | 1.4.0 | 47 of 96 | 3 of 4 |
| C | 1.3.0 | 1.5.0 | **71 of 96** | **3 of 4** |
| D | reference | 1.5.0 | 71 of 96 | 2 of 4 |

"Agree" includes agreeing that there is no number. The evidence statements use a plain requirement, so extraction does not change them.
Exposed data, new versions: 8.4 test 479 → 594 of 602 right, false confirmations 42 → 0; 8.5 test requirement F1 95.6 → 98.7%. These sets were
known during the work and are no proof.

## 13. New frozen synthetic test results

`reliability_v2`: 12 adverts, 6 CVs, 96 statements, 4 pairs. Freeze `phase8.7a-before-test-split` (1,786 files) was recorded and verified,
then the test was run once. The interpretation rules, labels and criteria were not changed afterwards.

- **The first run stopped** in the evaluation tool, after extraction and evidence and before the four pairs: the tool built
  a reference that the engine's own check refuses. The tool was corrected and the run repeated; all
  extraction and evidence numbers were identical. The first output is kept in `evaluation/benchmarks/reliability_v2/phase8.7a-first/test/`.
- One change of the engine followed, a limit on repeated searching (section 19). The frozen test and 537 adverts give the same output; only a
  single statement of more than 2,000 characters or 200 separators could be read differently, also with older configurations.

| Target | Result | |
|---|---|---|
| Certificates F1 95 | 100 (5 of 5) | met |
| Evidence positions, repeatability, semantic isolation 100 | 100 | met |
| Requirements 95 | 90.1 | missed |
| Employment 95 | 90.0 | missed |
| Denial precision 98, recall 98 | 93.8, 88.2 | missed |
| Confirmed precision 97, recall 92 | 80.6, 76.3 | missed |
| Conditions precision 95, recall 95 | 87.5, 41.2 | missed |
| Groups 95, compound lists 98 | 62.1, 60.0 | missed |
| Priority macro-F1 95 | 57.9 | missed |
| Education F1 95 | 30.8 | missed |

Counts and intervals: [EXTRACTION_RELIABILITY_V3.md](EXTRACTION_RELIABILITY_V3.md).

## 14. Remaining accuracy limitations

Wording of an unknown kind; work around a tool read as use; headings; conditions in brackets or after "once", "for any", "except at"; degrees in
sentences; skill names outside the taxonomy. The sample is small and invented. **Recommended next:** 200 to 300 statements and 40
adverts labelled by two people.

## 15. Score impact

The formulas are unchanged. Development pairs: mean error 8.9 points, largest 26.7 → 0. Frozen test, only two pairs with both numbers:
A had errors of 0 and 50, C none. For one pair C correctly gives no number where A gave 66.7; for another C gives none although 66.7
was expected. A small sample: it shows the direction, not the size. One false confirmation still adds about 20
points of its category with five skills, one missed condition takes about 20 away. Denominator effects are listed in the
[handover](PHASE8_8A_HANDOVER.md).

## 16. Coverage and abstention

Statements left open: 26 → 32 of 96, 24 were expected. The gain is therefore not bought by leaving everything open, but
8 more than needed are. Mean coverage of the test pairs fell 0.78 → 0.53, mostly because conditions are now open;
scores available fell from 3 to 2 of 4 (3 expected). All 12 missed requirements are reported as unresolved text.

## 17. Compatibility regression results

All 107 files of `compatibility_v3`: every result identical with old and new extraction. Parsing and compatibility versions unchanged.

## 18. API verification

Three real servers on 127.0.0.1 (active, without model, rollback) plus one with MiniLM on; all stopped.

- Compatibility and Job Match alone equal the parts of the combined response; one parse, one CV extraction.
- Another advert does not change compatibility. A missing model does not block a request.
- MiniLM ran in four combined requests: both scores identical. Also 121 of 121 in the interpretation run.
- `/health/ready` shows 2.7.0, 1.5.0, 1.2.0, 1.3.0, 1.2.0; the rollback server 2.6.0, 1.4.0, 1.2.0, 1.2.0, 1.2.0.

## 19. Performance and security

| | 8.7 | 8.7A |
|---|---|---|
| Combined request, one-page PDF | 1,087 ms | 1,089 ms |
| 15-page PDF | 1,948 ms | 1,967 ms |
| Word file | 966 ms | 947 ms |
| Reading an advert (inside) | 1.6 ms | 2.2 ms |
| Extraction and matching together (inside) | 5.5 ms | 6.1 ms |
| Peak memory of the server without, with MiniLM | 79 MB, - | 79 MB, 558 MB |

Two cases of quadratic time were found and limited. One was new in this step (24,000 characters of "if", over 60 s → under 3 s). **The other was
already in the released versions**: a 48,000-character line of commas, allowed by the API, took minutes → 3.6 s, more on a busy computer. Memory excludes the short parser process.
The security tests were run alone; one had failed earlier only because a benchmark ran beside it.

## 20. Configuration versions

| | Active | Rollback (all three together) |
|---|---|---|
| Extraction | **1.3.0** | 1.2.0 |
| Matching | **1.5.0** | 1.4.0 |
| Scoring (same formulas) | **2.7.0** | 2.6.0 |
| Parsing, compatibility | 1.2.0, 1.2.0 | unchanged |

Set in `.env` and `.env.example`; other settings untouched. To roll back, set the three values, restart, and check `/health/ready`.

## 21. Automated test results

| Suite (seven parts at the same time, security alone) | Active versions | Historical defaults |
|---|---|---|
| Matching, experience | 394, 2 skipped | 394, 2 skipped |
| API | 106 | 106 |
| Extraction, regression, unit | 1,525 | 1,525 |
| Parsing, document analysis | 117, 1 skipped | 117, 1 skipped |
| Eligibility, interpretation, reliability | 447, 1 expected failure | 447, 1 expected failure |
| Compatibility | 594, 1 skipped | 594, 1 skipped |
| Semantic, with the real MiniLM | 199 | 199 |
| Security, alone | 52 | 52 |
| **Total** | **3,434 passed** | **3,434 passed** |

In the last full run two new time tests failed in both setups (6 to 8 s against a limit of 5 s, under load; one of them also
alone). The limit is now 15 s; the faults they look for took 50 s and more. The reliability tests were then repeated in both setups and passed; the other parts were
not repeated, because only that test changed. An earlier full run found eight failures in `test_positive_evidence.py`:
three were real faults of the new rules and were corrected, five changed their expected status (section 22).

ruff and format clean, mypy strict clean (134 files), `pip check` clean, the four model folders match their locked hashes. Repeated benchmarks: 8.3
manipulation 744 cases per split, no credit gained by hidden, copied or repeated text; 8.4, 8.5, 8.6 and 8.7 as above.
All of them were repeated on the final code.

## 22. Modified files

- New source: `extraction/jd_clauses.py`, `matching/clauses.py`. Changed: 13 files in `extraction/`, `matching/config.py`,
  `matching/safeguards.py`, the help text in `api/routes/scoring.py`.
- New configurations: extraction 1.3.0, matching 1.5.0, scoring 2.7.0.
- New data and tools: `reliability_v2`, `run_reliability_v2.py`, `run_step87a_benchmarks.py`, `compare_clause_readers.py`; profile
  `phase8_7a` in `freeze.py`.
- Tests: new `test_clause_reading.py` (77). `test_job_match_score.py` no longer relies on position ids. `test_positive_evidence.py`: for five
  sentences ("Interested in Python", "I have avoided PHP so far") matching 1.5.0 expects `not_evidenced`, as the rubric says for plans and denials;
  older versions keep the old expectation. That is a changed expectation, please look at it.
- Five new documents; README, architecture, plan and four documents updated.

## 23. Human-review status

Postponed. The 512 rows, workbooks, packages, rubrics and labels are unchanged. No reviewer was simulated.

## 24. Resume Strength roadmap

Unchanged and **not implemented**: a third separate score with provisional weights 30 achievements, 25 ATS compatibility, 20 language, 15
completeness, 10 professional evidence ([proposal](RESUME_STRENGTH_ARCHITECTURE.md)).

## 25. Production readiness

**Not ready for production.** Most accuracy targets are missed, nothing is validated by people, the scores are uncalibrated. Suitable for local, explained use
in which a person checks the listed requirements, above all their conditions and priorities.

## 26. Readiness for step 8.8A

The arithmetic can be worked on, because it can be tested with reference requirements. **Its results must not be calibrated on
these readings.** Not started. [Handover](PHASE8_8A_HANDOVER.md).
