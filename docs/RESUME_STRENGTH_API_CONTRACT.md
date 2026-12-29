# Resume Strength: API contract (proposal for 9.1E)

**There is no such endpoint.** A test checks that none exists. The existing endpoints and their responses are unchanged.

One trace is visible: the API schema lists `resume_strength` as a possible `score_type`, because all scores share that type. No endpoint returns it.

## `POST /api/v1/scoring/resume-strength`

`multipart/form-data`, limits and errors like `/api/v1/scoring/compatibility`:

| Field | Required | Meaning |
|---|---|---|
| `file` | yes | the CV |
| `career_profile` | no | `student_graduate`, `early_career`, `mid_career`, `senior`, `career_changer`; default `unspecified` |

No job description: a field with one is refused with 422, so that nobody believes it had an effect.

## Response 200

The model `ResumeStrengthAssessment`, as it exists now:

| Field | Content |
|---|---|
| `score.status` | `computed`, `incomplete`, `insufficient_information`, `unavailable` |
| `score.value`, `score.value_meaning` | number or null, and what it is (complete score or documented minimum) |
| `score.coverage`, `score.bounds` | what was checked, and the range |
| `score.components`, `score.contributions` | categories and single rules; they add up to the value |
| `score.prerequisites`, `score.inventory` | why there is no value |
| `score.recommendations` | advice with its basis |
| `score.calibration`, `score.algorithm_version`, `score.config_version` | `uncalibrated`, versions |
| `career_profile` | as given; never guessed |
| `findings` | shortfalls with rule, state, reason, place, advice and whether they count |
| `compatibility` | the compatibility score as it was |
| `rules_without_analyser` | must be empty once a value is shown |
| `note` | what the number is not |

Places are positions in the document, not text. The caller has the CV; the response does not repeat it.

```json
{
  "score": {
    "score_type": "resume_strength", "status": "unavailable", "value": null, "bounds": null,
    "config_version": "1.0.0", "algorithm_version": "3.0.0"
  },
  "career_profile": "unspecified",
  "findings": [],
  "rules_without_analyser": ["RS-ACH-001", "RS-ACH-002", "…"]
}
```

This shortened example is what the foundation gives today. No example with a number is shown, because none could be true.

## Errors

Same codes as the other scoring endpoints. An unreadable or unsupported document is no error of the caller: 200 with `unavailable`.

## Combined endpoint

May later get an **optional** key `resume_strength` next to `compatibility` and `job_match`. Absent by default, so existing clients see no change. No combined number.

## Rules for clients

1. Read `value_meaning` before `value`. Show a minimum as "at least".
2. Show the compatibility score separately and never add the two.
3. Do not rank or reject people with it.

## Still to be decided in 9.1E

The setting for the active policy version, whether the endpoint exists while values are uncalibrated, and the wording of a minimum.
