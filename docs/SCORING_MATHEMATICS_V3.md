# Scoring mathematics, algorithm 3.0.0

Step 8.8A. Used by scoring policy 3.0.0. The formulas of policies 2.0.0 to 2.7.0 (algorithm 2) stay as they are in
[SCORING_MATHEMATICS.md](SCORING_MATHEMATICS.md), and those policies still give exactly their old results.
Code: [aggregation.py](../src/ats_engine/scoring/aggregation.py). All weights and credits are unchanged and **uncalibrated**.

## What was wrong

Algorithm 2 divided by the *evaluated* weight. A criterion that became unknown left the denominator:

| Two requirements of equal weight | Algorithm 2 | Algorithm 3 |
|---|---|---|
| one confirmed, one not evidenced | 50 | 50 |
| one confirmed, one **unknown** | **100** | 50, "documented minimum", bounds 50 to 100 |

So knowing less gave a better score.

## Formula

Symbols as before: *W*ₖ category weight, *u*ᵢ weight inside the category, *c*ᵢ credit, *A* all applicable criteria, *E* the evaluated ones.

    wᵢ       = Wₖ × uᵢ / Σ(u of Aₖ), then divided by the sum of all applicable weights, so that Σ wᵢ = 1
    minimum  = 100 × [ Σ_E wᵢ × cᵢ  +  Σ_open wᵢ × min creditᵢ ]
    maximum  = 100 × [ Σ_E wᵢ × cᵢ  +  Σ_open wᵢ × max creditᵢ ]
    coverage = Σ_E wᵢ
    value    = minimum
    points of a criterion = 100 × wᵢ × (cᵢ, or min creditᵢ if open)        they sum to the value

An open criterion has credit 0 to 1 unless a rule gives it a smaller range. If nothing is open, minimum = maximum = the
old score: **complete scores have not changed**.

`evaluated_only_value` still reports the old average, as a diagnostic. It is not a result.

## Example

Weight 0.7 met, 0.1 not met, 0.2 unknown: value 70 (`documented_minimum`), bounds 70 to 90, coverage 80%, evaluated-only 87.5.
If the unknown criterion turns out unmet the value stays 70. If it is met the value becomes 90.

## Conditions

For "Docker, if the client requires it" nobody knows whether the requirement applies. If it does not, it leaves the
denominator, so there are 2ⁿ possible denominators for *n* conditions. The simple bounds still hold for all of them:

1. A criterion that does not apply leaves *S*/*T* (credit sum over weight sum of the rest).
2. Counting it with credit *S*/*T* gives (*S* + *w*·*S*/*T*) / (*T* + *w*) = *S*/*T*, the same score.
3. *S*/*T* lies in [0, 1], which is the range the open criterion already has.

So every case "does not apply" is equal to a case "applies, with some credit from 0 to 1". The same holds when a whole
category disappears. This needs the full range 0 to 1, which the schema enforces for `applicability_uncertain`.
A test decides every condition of 200 random sets in every way and finds no score outside the bounds.

Two limits:

* The bounds are safe but can be wider than needed. If a conditional requirement is met by the CV, the minimum still counts 0 for it.
* If *every* known criterion is conditional, it is possible that nothing applies. Then there is neither value nor bounds.

## Incomplete list of criteria

A formula can only add up criteria it knows. If a statement of the job description or a page was not read, the list itself is
incomplete, and no minimum over the known list is a minimum of the whole. Then value and bounds are null and
`inventory.known_part_bounds` describes the known part only. See [SCORE_UNCERTAINTY_POLICY.md](SCORE_UNCERTAINTY_POLICY.md).

## What was kept

Zero denominators give no number, not 0 or 100. One requirement or one root cause counts once: two criteria with the same identity
are an error. Groups (AND, OR, at least *n*, nested) are decided before the arithmetic and enter as one criterion. Sums use
`math.fsum`; nothing is rounded before display; invalid input raises an error.

## Checks

| Check | Extent |
|---|---|
| Hand-calculated cases, written before the formula | 50 (30 job match, 10 compatibility, 10 whole texts) |
| Same numbers recalculated with exact fractions, outside the engine | 50 of 50 |
| Random sets: range, points sum, minimum ≤ maximum, order, monotonicity, losing information, conditions, missing inventory | 200 sets each |

The cases are in [scoring_math_v1](../evaluation/datasets/scoring_math_v1/README.md), the tests in
[test_scoring_math_v3.py](../tests/unit/test_scoring_math_v3.py). They test arithmetic. They say nothing about accuracy on real CVs.
