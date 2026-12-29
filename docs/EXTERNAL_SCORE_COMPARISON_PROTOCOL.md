# Comparing with an external CV platform

## The observation

One CV got ATS Compatibility 100 here and about 28 on Resume Worded. That is **no measurement of an
error**: the two numbers answer different questions. It is also no proof that 100 is right. What 100
means and when it was wrong is in [SCORING_SATURATION_ANALYSIS.md](SCORING_SATURATION_ANALYSIS.md).

| | This engine: ATS Compatibility | A general CV score | A score for one job |
|---|---|---|---|
| Question | Can software read the file? | How good is the CV? | Does it fit this vacancy? |
| Wording, results, verbs | not looked at | usually the main part | partly |
| Keywords of a vacancy | not looked at | no | yes |
| Counterpart here | – | Resume Strength (planned, Phase 9.1) | Job Match |

A clean, simply built file with weak wording can correctly get 100 in the first column and a low
number in the second.

## Rules

1. Nothing is uploaded by this project or by the assistant. Only the owner of a CV may decide to do
   that, after reading the platform's terms and privacy statement.
2. Use invented CVs first. No CV of another person.
3. No scripts, no scraping, no copying of texts, checks, weights or bands of the platform.
4. The external number is **never** a label. No weight or rule is changed to come closer to it.

## Procedure, if the owner wants to do it

1. Take at least 20 invented CVs: clean, with a known file problem, with weak wording, and with both.
2. Write down before the comparison which of them software cannot read properly. That list is the
   reference, not the platform.
3. Record for each file: date, platform and page used, which **kind** of score it shows (general,
   for one job, or file format), the number, and the *categories* of the remarks in own words.
4. Record here: compatibility score, coverage, status, failed root causes; for a vacancy also Job Match.
5. Compare **only same kinds**. A general score has no counterpart here until Resume Strength gives values (Phase 9.1E).
6. Sort every difference:

| Kind | Meaning | Action |
|---|---|---|
| A | other question (wording, results, length) | note for Phase 9.1 |
| B | the platform names a file problem that is really in the file and was missed here | new fixture, then a rule |
| C | the platform names a file problem that is not in the file | none |
| D | a problem found here and not there | check the evidence, keep it if it holds |
| E | cannot be decided | leave open |

Only kind B leads to a change, and only after the problem was shown in the file itself.

## Pairs that may be compared

| Here | External | Allowed |
|---|---|---|
| Resume Strength | general CV score | from 9.1E |
| Job Match | score for one job, with the same job text | yes |
| ATS Compatibility | general CV score | **never**: another question |
| ATS Compatibility | a report about file format only | remarks yes, numbers no |

## Record of one comparison

| Field | Example |
|---|---|
| document | invented CV `S-014`, version 2, SHA-256 of the file |
| career profile | as chosen here; what the platform was told |
| kind of assessment | general or for one job (identifier of the job text) |
| here | value, `value_meaning`, coverage, bounds, categories, versions |
| external | date, number, categories in own words |
| difference | here minus external, as a fact and not as an error |
| remarks | same problem named by both / only here / only there, each checked in the document |
| limits | what the platform does not disclose; whether the value here is only a minimum |

A minimum is not compared as if it were a complete score. External numbers are secondary evidence and never labels; nothing is tuned to resemble them.

## Reporting

Report counts per kind. Do not report an average difference or a correlation as accuracy: the scales are
different and the platform's method is not known.
