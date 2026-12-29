# Migration to scoring 3.0.0

For everyone who reads the three `/api/v1/scoring/*` endpoints. Reasons: [SCORE_UNCERTAINTY_POLICY.md](SCORE_UNCERTAINTY_POLICY.md).
Requests, paths and existing field names are unchanged. **The meaning of `value` has changed for incomplete scores.**

## What to change in a client

| Before | Now |
|---|---|
| Show `value` | read `value_meaning` first |
| `status: incomplete` with a value: average of what was evaluated | the documented **minimum**: show "at least 66.7, at most 100" |
| Value although statements or pages were not read | `value: null`, `status: insufficient_information`; `inventory.known_part_bounds` describes the known part |
| Old number needed for a comparison | `evaluated_only_value`, a diagnostic. Do not show it as the result |
| Points of a criterion refer to the evaluated weight | they refer to the whole applicable weight and still add up to `value` |
| `job.conditional` only | also `applicability`: `applies`, `does_not_apply`, `unresolved`, `incompletely_read` |

Do not compare or average numbers of policies 2.x and 3.0.0. `config_version` and `algorithm_version` are in every result.

## New fields

| Field | Values | With a 2.x policy |
|---|---|---|
| `value_meaning` | `complete_score`, `documented_minimum`, `withheld` | null |
| `evaluated_only_value` | number or null | null |
| `inventory` | `established`, `reasons`, `known_part_bounds` | null |
| `contributions[].criterion.applicability_uncertain` | true if nobody knows whether it applies | set as well; the numbers do not change |
| `contributions[].criterion.job.applicability` | see above, or null | set as well |
| Warning `SCO-106` | part of a statement was not understood, the requirement stays open | never |

All additions are optional, so a client that ignores unknown fields keeps working. A client that refuses unknown fields must be updated even with
a 2.x policy. The stated value of a job match with unread text is now often null: make sure that null is not shown as 0.

## Example

The CV proves Excel. The job asks for Excel and for "Docker if required by the client".

```json
{
  "status": "incomplete", "value": 50.0, "value_meaning": "documented_minimum",
  "bounds": {"lower": 50.0, "upper": 100.0}, "coverage": {"ratio": 0.5},
  "evaluated_only_value": 100.0,
  "inventory": {"established": true, "reasons": [], "known_part_bounds": null}
}
```

Policy 2.7.0 gave `value: 100.0`. With `applicability` `{"<id>": false}` the score becomes complete: 100. With `true` it is 50.

## Activate and roll back

Policy 3.0.0 is active in `.env`. It needs matching 1.1.0 to 1.5.0 and compatibility 1.1.0 or 1.2.0, like 2.7.0.

```powershell
(Get-Content .env) -replace '^ATS_SCORING_CONFIG_VERSION=.*','ATS_SCORING_CONFIG_VERSION=2.7.0' | Set-Content .env -Encoding ascii
```

Restart the server. `GET /health/ready` must show `scoring_config_version: 2.7.0` and `scoring_algorithm_version: 2.2.0`. Nothing else has to be
rolled back: extraction, matching, parsing and compatibility are untouched. The code default without `.env` is still the historical 2.2.0.

An unknown version, or a scoring policy that does not know the active matching or compatibility version, stops the server at start.
A policy that joins algorithm 3 with the old value, or algorithm 2 with the new one, is refused as well.
