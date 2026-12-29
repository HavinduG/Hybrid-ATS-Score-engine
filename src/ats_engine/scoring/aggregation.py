"""The arithmetic of both scores: weights, coverage, bounds, availability and breakdown.

Pure functions over ``ScoreCriterion``. Nothing here knows a document, a requirement, a web
request or a model, and nothing here decides a credit: that is the work of steps 7.2 and 7.3.
Formulas and examples: docs/SCORING_MATHEMATICS.md, and for algorithm 3 (``shared.headline:
documented_minimum``) docs/SCORING_MATHEMATICS_V3.md.

Invalid input raises ``ValueError``. It is never clamped or repaired. ``math.fsum`` makes every
sum independent of the order of the criteria.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from ats_engine.domain.scoring import (
    UNRESOLVED,
    WITH_VALUE,
    CriterionContribution,
    CriterionState,
    ExcludedFinding,
    MandatorySummary,
    Prerequisite,
    ScoreBounds,
    ScoreComponent,
    ScoreCoverage,
    ScoreCriterion,
    ScoreInventory,
    ScoreLimitation,
    ScoreRecommendation,
    ScoreResult,
    ScoreStatus,
    ScoreType,
    ScoringWarning,
    meaning_of,
)
from ats_engine.scoring.config import check_weight_sum
from ats_engine.scoring.policy import ScoringPolicy
from ats_engine.scoring.resume_policy import ResumeStrengthPolicy

MAX_CRITERIA: Final = 10_000
_ROUNDING: Final = 1e-9  # 0.7 + 0.1 is a little less than 0.8
_APPLICABLE: Final = UNRESOLVED | {CriterionState.EVALUATED}
_MINIMUM_NOTE: Final = (
    "Lower: the documented minimum credit. Upper: the result if every open criterion were met. "
    "Not a confidence interval, and blind to errors of parsing, extraction and matching."
)
_KNOWN_PART_NOTE: Final = (
    "Only the known part of the criteria. Requirements or pages may be missing, so the score of "
    "the whole can lie outside. Not a confidence interval."
)


def round_for_display(value: float, decimals: int) -> float:
    """Half up, as people expect. Only for display: never feed the result into a calculation."""
    return float(Decimal(repr(value)).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP))


def applied_weights(
    criteria: Sequence[ScoreCriterion], categories: Mapping[str, float]
) -> dict[str, float]:
    """Criterion id -> weight in the whole score.

    A category's weight is divided among its applicable criteria, so a category does not gain
    influence by having many of them. A category without an applicable criterion has no weight.
    """
    members: dict[str, list[float]] = {name: [] for name in categories}
    for c in criteria:
        if c.state in _APPLICABLE:
            members[c.category].append(c.weight)
    sums = {name: math.fsum(weights) for name, weights in members.items()}
    return {
        c.criterion_id: categories[c.category] * (c.weight / sums[c.category])
        if c.state in _APPLICABLE and sums[c.category] > 0
        else 0.0
        for c in criteria
    }


def calculate_score(
    score_type: ScoreType,
    criteria: Iterable[ScoreCriterion],
    policy: ScoringPolicy | ResumeStrengthPolicy,
    *,
    category_weights: Mapping[str, float] | None = None,
    uncertain_categories: Collection[str] = (),
    gaps: Sequence[str] = (),
    mandatory: MandatorySummary | None = None,
    warnings: Sequence[ScoringWarning] = (),
    withheld: tuple[ScoreStatus, Sequence[str]] | None = None,
    prerequisites: Sequence[Prerequisite] = (),
    excluded_findings: Sequence[ExcludedFinding] = (),
    recommendations: Sequence[ScoreRecommendation] = (),
    limitations: Sequence[ScoreLimitation] = (),
) -> ScoreResult:
    """Value, coverage, bounds and breakdown of criteria whose credits were already decided.

    ``category_weights`` replaces the weights of the policy, for a job-specific profile.
    ``uncertain_categories``: their requirements could not be extracted reliably. Without a known
    criterion such a category still lowers the coverage, instead of looking absent.
    ``gaps``: open points without a criterion. They make the score incomplete and withhold the
    bounds, which could not include them.
    ``withheld``: status and reasons if a prerequisite is missing. Then there is no value, whatever
    the coverage is, and no bounds, because the criteria do not describe such a document.
    """
    weights, minimum = _part(score_type, policy)
    if category_weights is not None:
        weights = dict(category_weights)
    place = {name: i for i, name in enumerate(weights)}
    items = sorted(criteria, key=lambda c: (place.get(c.category, len(place)), c.criterion_id))
    _validate(items, weights, uncertain_categories)

    share = applied_weights(items, weights)
    applicable = {c.category for c in items if c.state in _APPLICABLE}
    blank = [weights[n] for n in weights if n in uncertain_categories and n not in applicable]
    done = [c for c in items if c.state is CriterionState.EVALUATED]
    evaluated = math.fsum(share[c.criterion_id] for c in done)
    total = math.fsum([*share.values(), *blank])
    documented = policy.shared.headline == "documented_minimum"
    # Algorithm 3 divides by all applicable weight and gives open criteria their proven minimum.
    credits = {
        c.criterion_id: c.min_credit if documented and c.state in UNRESOLVED else c.credit or 0.0
        for c in items
    }
    earned = math.fsum(share[c.criterion_id] * credits[c.criterion_id] for c in items)

    coverage = ScoreCoverage(
        total_weight=total,
        evaluated_weight=evaluated,
        unresolved_weight=math.fsum(
            [*(share[c.criterion_id] for c in items if c.state in UNRESOLVED), *blank]
        ),
        excluded_weight=math.fsum(weights[n] for n in weights if not _has_weight(n, items, share))
        - math.fsum(blank),
        ratio=evaluated / total if total > 0 else None,
        states=dict(sorted(Counter(c.state for c in items).items())),
        uncertain_categories=[n for n in weights if n in uncertain_categories],
        gaps=list(gaps),
    )
    status, reasons = _availability(
        coverage, minimum, has_criteria=bool(applicable), whole_inventory=documented
    )
    if withheld is not None:
        status, reasons = withheld[0], [*withheld[1], *reasons]
    whole = total if documented else evaluated
    value = 100.0 * (earned / whole) if status in WITH_VALUE else None
    # What has no criterion is in no bound: with such open points bounds would look too certain.
    bounded = withheld is None and not gaps
    note = _MINIMUM_NOTE if documented else None
    known = known_part = None
    if documented:
        missing = [
            *coverage.gaps,
            *(f"May be missing: {n}." for n in coverage.uncertain_categories),
        ]
        sure = _certain(items, share)
        if withheld is None and coverage.total_weight > 0 and not sure:
            bounded = False  # if no condition holds there is no score, so no bound can be given
            reasons = [*reasons, "Every known criterion depends on an undecided condition."]
        if missing and withheld is None and sure:
            known = _bounds(items, share, math.fsum(share.values()), _KNOWN_PART_NOTE)
        known_part = ScoreInventory(
            established=not missing, reasons=missing, known_part_bounds=known
        )
    base = whole if value is not None else 0.0  # without a value, no part of one is shown
    return ScoreResult(
        score_type=score_type,
        status=status,
        value=value,
        rounded_value=None
        if value is None
        else round_for_display(value, policy.shared.display_decimals),
        components=[
            _component(
                name,
                weights[name],
                items,
                share,
                credits,
                base,
                documented=documented,
                uncertain=name in uncertain_categories,
                bounded=bounded and name not in uncertain_categories,
            )
            for name in weights
        ],
        contributions=[
            CriterionContribution(
                criterion=c,
                applied_weight=share[c.criterion_id] / total if total > 0 else 0.0,
                points=100.0 * (share[c.criterion_id] * credits[c.criterion_id] / base)
                if base
                else 0.0,
            )
            for c in items
        ],
        coverage=coverage,
        bounds=_bounds(items, share, total, note)
        if bounded and total > 0 and not uncertain_categories
        else None,
        value_meaning=meaning_of(status) if documented else None,
        evaluated_only_value=_average(done, share, evaluated)
        if documented and withheld is None
        else None,
        inventory=known_part,
        mandatory=mandatory,
        warnings=list(warnings),
        prerequisites=list(prerequisites),
        excluded_findings=list(excluded_findings),
        recommendations=list(recommendations),
        limitations=list(limitations),
        missing_information=reasons,
        calibration=policy.calibration,
        algorithm_version=policy.algorithm_version,
        config_version=policy.config_version,
    )


def empty_score(
    score_type: ScoreType, status: ScoreStatus, reason: str, policy: ScoringPolicy
) -> ScoreResult:
    """No calculation took place: no job description, or a file that could not be read."""
    return ScoreResult(
        score_type=score_type,
        status=status,
        missing_information=[reason],
        value_meaning=meaning_of(status)
        if policy.shared.headline == "documented_minimum"
        else None,
        calibration=policy.calibration,
        algorithm_version=policy.algorithm_version,
        config_version=policy.config_version,
    )


def _part(
    score_type: ScoreType, policy: ScoringPolicy | ResumeStrengthPolicy
) -> tuple[dict[str, float], float]:
    """Category weights and minimum coverage of one kind of score."""
    if isinstance(policy, ResumeStrengthPolicy) != (score_type is ScoreType.RESUME_STRENGTH):
        raise ValueError(f"this policy has no rules for {score_type}")
    if isinstance(policy, ResumeStrengthPolicy):
        return {k.value: c.weight for k, c in policy.categories.items()}, policy.minimum_coverage
    if score_type is ScoreType.ATS_COMPATIBILITY:
        file = policy.compatibility
        return {k.value: c.weight for k, c in file.categories.items()}, file.minimum_coverage
    job = policy.job_match
    return {k.value: c.weight for k, c in job.categories.items()}, job.minimum_coverage


def _has_weight(name: str, items: Sequence[ScoreCriterion], share: Mapping[str, float]) -> bool:
    return any(c.category == name and share[c.criterion_id] > 0 for c in items)


def _certain(items: Sequence[ScoreCriterion], share: Mapping[str, float]) -> bool:
    """Something with weight applies, whatever the open conditions turn out to be."""
    return any(share[c.criterion_id] > 0 and not c.applicability_uncertain for c in items)


def _average(
    done: Sequence[ScoreCriterion], share: Mapping[str, float], evaluated: float
) -> float | None:
    if evaluated == 0:
        return None
    return 100.0 * (math.fsum(share[c.criterion_id] * (c.credit or 0.0) for c in done) / evaluated)


def _validate(
    criteria: Sequence[ScoreCriterion],
    categories: Mapping[str, float],
    uncertain: Collection[str],
) -> None:
    if len(criteria) > MAX_CRITERIA:
        raise ValueError(f"more than {MAX_CRITERIA} criteria")
    if not all(math.isfinite(w) and w >= 0 for w in categories.values()):
        raise ValueError("category weights must be finite and not negative")
    check_weight_sum(categories.values(), "categories")
    if unknown := ({c.category for c in criteria} | set(uncertain)) - set(categories):
        raise ValueError(f"unknown categories: {sorted(unknown)}")
    for label, ids in (
        ("criterion ids", [c.criterion_id for c in criteria]),
        ("identities", [c.identity or c.criterion_id for c in criteria if c.state in _APPLICABLE]),
    ):
        if twice := sorted(i for i, n in Counter(ids).items() if n > 1):
            raise ValueError(f"{label} must be unique; counted more than once: {twice}")


def _availability(
    coverage: ScoreCoverage, minimum: float, *, has_criteria: bool, whole_inventory: bool
) -> tuple[ScoreStatus, list[str]]:
    reasons = [
        f"Criteria with the state {state.value}: {n}."
        for state, n in coverage.states.items()
        if state in UNRESOLVED
    ]
    reasons += [f"Requirements may be missing: {n}." for n in coverage.uncertain_categories]
    reasons += coverage.gaps
    if coverage.ratio is None:
        if coverage.complete and not has_criteria:
            return ScoreStatus.NOT_APPLICABLE, ["No criterion applies."]
        return ScoreStatus.UNAVAILABLE, [*reasons, "No applicable criterion carries weight."]
    if coverage.evaluated_weight == 0 or coverage.ratio < minimum - _ROUNDING:
        return ScoreStatus.INSUFFICIENT_INFORMATION, [
            *reasons,
            f"Evaluated share of the applicable weight: {coverage.ratio:.1%}; "
            f"provisional minimum: {minimum:.1%}.",
        ]
    if whole_inventory and (coverage.gaps or coverage.uncertain_categories):
        return ScoreStatus.INSUFFICIENT_INFORMATION, [
            *reasons,
            "The list of criteria is not complete. What was calculated describes only the known "
            "part.",
        ]
    return (ScoreStatus.COMPUTED if coverage.complete else ScoreStatus.INCOMPLETE), reasons


def _bounds(
    items: Sequence[ScoreCriterion],
    share: Mapping[str, float],
    total: float,
    note: str | None = None,
) -> ScoreBounds:
    """An undecided condition needs no case of its own: a criterion that does not apply gives the
    same result as one with the average credit of the others, and that lies between 0 and 1."""

    def result(*, best: bool) -> float:
        parts = []
        for c in items:
            credit = c.credit
            if credit is None:
                credit = c.max_credit if best else c.min_credit
            parts.append(share[c.criterion_id] * credit)
        return 100.0 * (math.fsum(parts) / total)

    limits = {"lower": result(best=False), "upper": result(best=True)}
    return ScoreBounds(**limits) if note is None else ScoreBounds(**limits, note=note)


def _component(  # noqa: PLR0917 - called once, next to the values it needs
    name: str,
    configured: float,
    items: Sequence[ScoreCriterion],
    share: Mapping[str, float],
    credits: Mapping[str, float],
    base: float,
    *,
    documented: bool,
    uncertain: bool,
    bounded: bool,
) -> ScoreComponent:
    own = [c for c in items if c.category == name and c.state in _APPLICABLE]
    done = [c for c in own if c.state is CriterionState.EVALUATED]
    weight = math.fsum(share[c.criterion_id] for c in done)
    applicable = math.fsum(share[c.criterion_id] for c in own)
    text = f"{len(done)} of {len(own)} applicable criteria evaluated."
    earned = math.fsum(share[c.criterion_id] * credits[c.criterion_id] for c in own)
    # The weight that the value of this category stands for.
    basis = applicable if documented else weight
    raw = points = None
    if uncertain and not own:
        status = ScoreStatus.INSUFFICIENT_INFORMATION
        text = "It is not certain whether this category applies."
    elif not own:
        status, text = ScoreStatus.NOT_APPLICABLE, "No criterion of this category applies."
    elif applicable == 0:
        status, text = ScoreStatus.NOT_APPLICABLE, "The criteria of this category have no weight."
    elif base == 0 or (weight == 0 and earned == 0):
        status = ScoreStatus.INSUFFICIENT_INFORMATION
    else:
        whole = len(done) == len(own) and not uncertain
        status = ScoreStatus.COMPUTED if whole else ScoreStatus.INCOMPLETE
        raw = earned / basis
        points = 100.0 * raw * (basis / base)
    return ScoreComponent(
        name=name,
        status=status,
        weight=basis / base if base and (documented or points is not None) else 0.0,
        configured_weight=configured,
        raw_value=raw,
        weighted_points=points,
        explanation=text,
        coverage=weight / applicable if applicable > 0 else None,
        bounds=_bounds(own, share, applicable, _MINIMUM_NOTE if documented else None)
        if applicable > 0 and bounded and (not documented or _certain(own, share))
        else None,
    )
