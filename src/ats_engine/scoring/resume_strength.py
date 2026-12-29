"""Resume Strength: from decisions about rules to a score, with the shared arithmetic.

``assess`` is the complete score. It has no value and no bounds until every scored rule is listed in
``experimental_scoring`` of the policy. ``assess_category`` shows one category alone (phase 9.1B).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from typing import Final

from ats_engine.domain.resume_strength import (
    CategoryAssessment,
    CompatibilitySource,
    ResumeStrengthAssessment,
    ResumeStrengthCategory,
    ResumeStrengthContext,
    ResumeStrengthFinding,
    RuleDecision,
    RuleEligibility,
    RuleProof,
    RuleState,
)
from ats_engine.domain.scoring import (
    UNRESOLVED,
    CriterionState,
    ExcludedFinding,
    Prerequisite,
    RecommendationBasis,
    ScoreCriterion,
    ScoreRecommendation,
    ScoreResult,
    ScoreStatus,
    ScoreType,
)
from ats_engine.scoring.aggregation import calculate_score
from ats_engine.scoring.resume_policy import ResumeRule, ResumeStrengthPolicy

_COMPATIBILITY: Final = ResumeStrengthCategory.ATS_COMPATIBILITY.value
_STATES: Final = {
    RuleState.MET: CriterionState.EVALUATED,
    RuleState.MEASURED: CriterionState.EVALUATED,
    RuleState.UNMET: CriterionState.EVALUATED,
    RuleState.UNKNOWN: CriterionState.UNKNOWN,
    RuleState.UNSUPPORTED: CriterionState.UNSUPPORTED,
    RuleState.NOT_APPLICABLE: CriterionState.NOT_APPLICABLE,
}
_SHORT: Final = {RuleState.UNMET, RuleState.MEASURED}


def assess(
    decisions: Iterable[RuleDecision],
    compatibility: ScoreResult,
    context: ResumeStrengthContext,
    policy: ResumeStrengthPolicy,
    *,
    analysers: Collection[str] | None = None,
) -> ResumeStrengthAssessment:
    """``compatibility`` is the finished score of the same file. No job description is involved.

    ``analysers``: only tests of the arithmetic pass it.
    """
    if analysers is None:
        analysers = policy.experimental_scoring
    _check_source(compatibility, policy)
    given = _checked(decisions, context, policy, analysers)
    absent = sorted(r.id for r in policy.scored if r.id not in analysers)
    readable = compatibility.status is not ScoreStatus.UNAVAILABLE
    conditions = _prerequisites(context, policy, readable=readable, absent=absent)
    missing = [p.reason for p in conditions if not p.met]
    blocked = (
        ScoreStatus.UNAVAILABLE if absent or not readable else ScoreStatus.INSUFFICIENT_INFORMATION
    )
    imported = _imported(compatibility)
    causes = {c.identity: c for c in imported}
    excluded: list[ExcludedFinding] = []
    criteria = [
        _criterion(rule, given.get(rule.id), context, causes, excluded, ready=rule.id in analysers)
        for rule in policy.scored
        if readable
    ]
    score = calculate_score(
        ScoreType.RESUME_STRENGTH,
        [*imported, *criteria],
        policy,
        # Without bounds of its own the category may hide anything from 0 to 100 and more criteria.
        uncertain_categories=[_COMPATIBILITY] if readable and not compatibility.bounds else [],
        gaps=[f"Not read: {part}." for part in context.unread],
        withheld=(blocked, missing) if missing else None,
        prerequisites=conditions,
        excluded_findings=excluded,
        recommendations=_recommendations(policy, given, excluded),
    )
    return ResumeStrengthAssessment(
        score=score,
        career_profile=context.career_profile,
        findings=[
            _finding(rule, found, scored=rule.eligibility is RuleEligibility.SCORING)
            for rule in policy.rules
            if (found := given.get(rule.id)) and found.state in _SHORT
        ],
        compatibility=_source(compatibility),
        rules_without_analyser=absent,
    )


def assess_category(
    category: ResumeStrengthCategory,
    decisions: Iterable[RuleDecision],
    context: ResumeStrengthContext,
    policy: ResumeStrengthPolicy,
) -> CategoryAssessment:
    """One category with the shared arithmetic, for diagnosis: no complete score comes from it.

    A scored rule that has not passed its test keeps its weight and stays open, whatever its
    analyser says, so its weight does not move to the rules that passed.
    """
    if category is ResumeStrengthCategory.ATS_COMPATIBILITY:
        raise ValueError("this category is imported from the compatibility score")
    active = policy.experimental_scoring
    rules = {r.id: r for r in policy.rules if r.category is category}
    found = {d.rule_id: d for d in decisions}
    if strange := found.keys() - rules.keys():
        raise ValueError(f"decisions of another category: {sorted(strange)}")
    waiting = {r.id for r in policy.scored if r.id not in active}
    given = _checked((d for i, d in found.items() if i not in waiting), context, policy, active)
    criteria = [
        _criterion(rule, given.get(i), context, {}, [], ready=i in active)
        for i, rule in rules.items()
        if rule.eligibility is RuleEligibility.SCORING
    ]
    criteria = [
        c.model_copy(update={"reason": "Open: the analyser of this rule missed its test target."})
        if c.criterion_id in found and c.criterion_id in waiting
        else c
        for c in criteria
    ]
    missing = [
        p.reason for p in _prerequisites(context, policy, readable=True, absent=[]) if not p.met
    ]
    score = calculate_score(
        ScoreType.RESUME_STRENGTH,
        criteria,
        policy,
        category_weights={category.value: 1.0},
        gaps=[f"Not read: {part}." for part in context.unread],
        withheld=(ScoreStatus.INSUFFICIENT_INFORMATION, missing) if missing else None,
    )
    return CategoryAssessment(
        category=category,
        weight=policy.categories[category].weight,
        config_version=policy.config_version,
        bounds=score.bounds,
        coverage=score.coverage.ratio if score.coverage and not missing else None,
        criteria=criteria,
        findings=[
            _finding(rules[i], d, scored=i in active)
            for i, d in found.items()
            if d.state in _SHORT
            or (d.state is RuleState.UNKNOWN and rules[i].eligibility is RuleEligibility.SCORING)
        ],
        not_assessed=[*missing, *(f"Not read: {part}." for part in context.unread)],
    )


def _finding(rule: ResumeRule, found: RuleDecision, *, scored: bool) -> ResumeStrengthFinding:
    return ResumeStrengthFinding(
        rule_id=rule.id,
        category=rule.category,
        state=found.state,
        scored=scored,
        explanation=rule.explanation,
        reason=found.reason,
        evidence=found.evidence,
        action=rule.action,
        limitation=rule.limitations,
    )


def _check_source(source: ScoreResult, policy: ResumeStrengthPolicy) -> None:
    if source.score_type is not ScoreType.ATS_COMPATIBILITY:
        raise ValueError("the category needs an ATS compatibility score")
    if source.config_version not in policy.compatibility_scoring_versions:
        raise ValueError(f"scores of policy {source.config_version} cannot be used here")


def _source(source: ScoreResult) -> CompatibilitySource:
    if source.value_meaning is None:
        raise ValueError("the compatibility score does not say what its value means")
    return CompatibilitySource(
        status=source.status,
        value=source.value,
        value_meaning=source.value_meaning,
        coverage=source.coverage.ratio if source.coverage else None,
        bounds=source.bounds,
        config_version=source.config_version,
    )


def _checked(
    decisions: Iterable[RuleDecision],
    context: ResumeStrengthContext,
    policy: ResumeStrengthPolicy,
    analysers: Collection[str],
) -> dict[str, RuleDecision]:
    rules = {r.id: r for r in policy.rules}
    given: dict[str, RuleDecision] = {}
    for d in decisions:
        rule = rules.get(d.rule_id)
        if rule is None or rule.eligibility in {RuleEligibility.IMPORTED, RuleEligibility.NONE}:
            raise ValueError(f"no decision is possible for {d.rule_id}")
        counts = rule.eligibility is RuleEligibility.SCORING
        if counts and d.rule_id not in analysers:
            raise ValueError(f"{d.rule_id} has no analyser, so nobody can have decided it")
        if d.rule_id in given:
            raise ValueError(f"{d.rule_id} was decided twice")
        if d.state not in rule.credit_states:
            raise ValueError(f"{d.rule_id} cannot be {d.state}")
        located = d.state is RuleState.MEASURED or d.state is (
            RuleState.MET if rule.proves is RuleProof.PRESENCE else RuleState.UNMET
        )
        if located and not d.evidence:
            raise ValueError(f"{d.rule_id}: the decision names no place in the document")
        for e in d.evidence if counts else ():
            if e.span and any(
                e.span.start < x.end and x.start < e.span.end for x in context.ineligible
            ):
                raise ValueError(f"{d.rule_id}: text that may not count was used as evidence")
        given[d.rule_id] = d
    return given


def _prerequisites(
    context: ResumeStrengthContext,
    policy: ResumeStrengthPolicy,
    *,
    readable: bool,
    absent: list[str],
) -> list[Prerequisite]:
    least = policy.prerequisites.minimum_described_entries
    return [
        Prerequisite(
            prerequisite_id="analysers_for_every_scored_rule",
            met=not absent,
            reason=f"{len(absent)} of {len(policy.scored)} scored rules have no analyser yet.",
        ),
        Prerequisite(
            prerequisite_id="readable_document",
            met=readable,
            reason="The document could be read." if readable else "The document could not be read.",
        ),
        Prerequisite(
            prerequisite_id="supported_language",
            met=context.language in policy.languages,
            reason=f"Language: {context.language or 'not known'}; supported: "
            f"{', '.join(policy.languages)}.",
        ),
        Prerequisite(
            prerequisite_id="minimum_described_entries",
            met=context.described_entries >= least,
            reason=f"{context.described_entries} described jobs, projects or studies; at least "
            f"{least} needed. A short CV is not a weak one, so there is no low number instead.",
        ),
    ]


def _imported(source: ScoreResult) -> list[ScoreCriterion]:
    """The criteria of the compatibility score with the weight they had in it.

    So its minimum, bounds, coverage and causes carry over exactly. One criterion made from the
    value could not say which part of it is open.
    """
    known_part = source.inventory and source.inventory.known_part_bounds
    if not (source.bounds or known_part):
        return []  # a prerequisite is missing: the criteria do not describe such a document
    return [
        c.criterion.model_copy(
            update={
                "criterion_id": f"RS-CMP-001/{c.criterion.criterion_id}",
                "identity": c.criterion.identity or c.criterion.criterion_id,
                "category": _COMPATIBILITY,
                "weight": c.applied_weight,
            }
        )
        for c in source.contributions
    ]


def _criterion(
    rule: ResumeRule,
    found: RuleDecision | None,
    context: ResumeStrengthContext,
    causes: dict[str | None, ScoreCriterion],
    excluded: list[ExcludedFinding],
    *,
    ready: bool,
) -> ScoreCriterion:
    credit: float | None = None
    applies = rule.applies_to(context.career_profile)
    if applies is False:
        state, reason = CriterionState.NOT_APPLICABLE, "Not for this career profile."
    elif found is None:
        state = CriterionState.NOT_EVALUATED
        reason = "The rule was not evaluated." if ready else "The rule has no analyser yet."
    else:
        state, reason = _STATES[found.state], found.reason
        if state is CriterionState.EVALUATED:
            credit = found.share if found.share is not None else float(found.state is RuleState.MET)
        same = [causes[c] for c in rule.defers_to if c in causes]
        if found.state in _SHORT and any(c.credit == 0 for c in same):
            state, credit = CriterionState.NOT_APPLICABLE, None
            reason = "Already counted under ATS compatibility."
            excluded.append(
                ExcludedFinding(
                    root_cause_id=rule.root_cause,
                    category=rule.category.value,
                    rule_ids=[rule.id],
                    reason=reason,
                    evidence=found.evidence,
                )
            )
        elif found.state in _SHORT and any(c.state in UNRESOLVED for c in same):
            state, credit = CriterionState.UNKNOWN, None
            reason = "Open: the file may hold it in a form that could not be read."
    unsure = applies is None and state is not CriterionState.NOT_APPLICABLE
    if unsure:
        credit = None
        if state is CriterionState.EVALUATED:
            state = CriterionState.UNKNOWN
        reason = f"Open: it depends on the career profile, which was not given. {reason}"
    return ScoreCriterion(
        criterion_id=rule.id,
        identity=rule.root_cause,
        category=rule.category.value,
        state=state,
        credit=credit,
        # A range is only known if the rule certainly applies.
        min_credit=found.least if found and state is CriterionState.UNKNOWN and not unsure else 0.0,
        max_credit=found.most if found and state is CriterionState.UNKNOWN and not unsure else 1.0,
        applicability_uncertain=unsure,
        reason=reason,
        root_cause_id=rule.root_cause,
        evidence=found.evidence if found else [],
        rule_ids=[rule.id],
        requires=["career_profile"] if unsure else found.requires if found else [],
        occurrences=found.occurrences if found else 0,
        recommendation=rule.action if found and found.state in _SHORT else None,
    )


def _recommendations(
    policy: ResumeStrengthPolicy, given: dict[str, RuleDecision], excluded: list[ExcludedFinding]
) -> list[ScoreRecommendation]:
    counted_elsewhere = {r for e in excluded for r in e.rule_ids}
    return [
        ScoreRecommendation(
            root_cause_id=rule.root_cause,
            basis=RecommendationBasis.DEMONSTRATED_FAILURE
            if rule.eligibility is RuleEligibility.SCORING
            else RecommendationBasis.NOT_SCORED,
            impact=rule.explanation,
            action=rule.action,
        )
        for rule in policy.rules
        if (d := given.get(rule.id)) and d.state in _SHORT and rule.id not in counted_elsewhere
    ]
