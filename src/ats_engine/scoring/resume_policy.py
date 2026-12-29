"""Resume Strength policy: category weights and the rule catalogue (``config/resume_strength``).

``experimental_scoring`` lists the scored rules whose analyser has passed its frozen test.
Policy 1.0.0 has none.
"""

from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Final, Literal

from pydantic import Field, model_validator

from ats_engine.domain.resume_strength import (
    CareerProfile,
    EvaluationMethod,
    ResumeStrengthCategory,
    RuleClass,
    RuleEligibility,
    RuleProof,
    RuleState,
)
from ats_engine.domain.scoring import CalibrationMetadata, CalibrationStatus
from ats_engine.scoring.config import (
    SEMVER_RE,
    _Strict,
    check_excluded,
    check_weight_sum,
    load_versioned,
)
from ats_engine.scoring.policy import CategoryWeight, PositiveUnit, SharedPolicy, _complete

Text = Annotated[str, Field(min_length=1)]
_C, _E, _M = ResumeStrengthCategory, RuleEligibility, EvaluationMethod
PREFIXES: Final = {
    _C.ACHIEVEMENTS_IMPACT: "RS-ACH-",
    _C.ATS_COMPATIBILITY: "RS-CMP-",
    _C.LANGUAGE_CLARITY: "RS-LNG-",
    _C.CONTENT_COMPLETENESS: "RS-CNT-",
    _C.PROFESSIONAL_EVIDENCE: "RS-EVD-",
}
_ALLOWED: Final = {
    RuleClass.OBJECTIVE: {_E.SCORING, _E.IMPORTED, _E.ADVISORY},
    RuleClass.HEURISTIC: {_E.SCORING, _E.EXPERIMENTAL, _E.ADVISORY},
    RuleClass.ADVISORY: {_E.ADVISORY},
    RuleClass.UNSUPPORTED: {_E.NONE},
}


class ResumeRule(_Strict):
    id: Annotated[str, Field(pattern=r"^RS-[A-Z]{3}-\d{3}$")]
    version: Annotated[int, Field(ge=1)]
    category: ResumeStrengthCategory
    objective: Text
    rule_class: RuleClass
    eligibility: RuleEligibility
    method: EvaluationMethod
    proves: RuleProof
    phase: Literal["9.1B", "9.1C", "9.1D", "9.1E", "later"]
    applicability: Text
    profiles: Annotated[list[CareerProfile], Field(min_length=1)]
    required_input: Annotated[list[Text], Field(min_length=1)]
    evidence_source: Text
    credit_states: list[RuleState]
    uncertainty: Text
    root_cause: Text
    # Causes of the compatibility score. If one of them failed, this rule does not count again.
    defers_to: list[Text] = Field(default_factory=list)
    related: list[str] = Field(default_factory=list)  # rules that read the same words
    explanation: Text
    action: Text
    limitations: Text
    calibration: CalibrationStatus

    @model_validator(mode="after")
    def _check(self) -> ResumeRule:
        if not self.id.startswith(PREFIXES[self.category]):
            raise ValueError(f"{self.id}: the id belongs to another category")
        if self.eligibility not in _ALLOWED[self.rule_class]:
            raise ValueError(f"{self.id}: {self.rule_class} rules cannot be {self.eligibility}")
        imported = self.category is _C.ATS_COMPATIBILITY
        if {self.eligibility is _E.IMPORTED, self.method is _M.IMPORTED} != {imported}:
            raise ValueError(f"{self.id}: exactly the compatibility category is imported")
        if CareerProfile.UNSPECIFIED in self.profiles or len(self.profiles) != len(
            set(self.profiles)
        ):
            raise ValueError(f"{self.id}: list each real profile once")
        if self.eligibility is _E.SCORING:
            if self.method not in {_M.DETERMINISTIC, _M.LINGUISTIC}:
                raise ValueError(f"{self.id}: {self.method} cannot give credit")
            if not {RuleState.MET, RuleState.UNMET, RuleState.UNKNOWN} <= {*self.credit_states}:
                raise ValueError(f"{self.id}: a scored rule must be able to stay open")
        if self.eligibility is _E.NONE and self.credit_states:
            raise ValueError(f"{self.id}: what cannot be evaluated has no credit states")
        return self

    def applies_to(self, profile: CareerProfile) -> bool | None:
        """None: the profile is not known, and it matters."""
        if len(self.profiles) == len(CareerProfile) - 1:
            return True
        return None if profile is CareerProfile.UNSPECIFIED else profile in self.profiles


class ResumePrerequisites(_Strict):
    readable_document: Literal[True]
    analysers_for_every_scored_rule: Literal[True]
    supported_language: Literal[True]
    minimum_described_entries: Annotated[int, Field(ge=1)]


class ResumeUncertaintyPolicy(_Strict):
    unread_text: Literal["withhold"]
    compatibility_without_bounds: Literal["withhold"]
    unknown_career_profile: Literal["open"]
    missing_decision: Literal["open"]
    cause_failed_in_compatibility: Literal["not_counted_again"]
    cause_open_in_compatibility: Literal["open"]


class ResumeStrengthPolicy(_Strict):
    config_version: Annotated[str, Field(pattern=SEMVER_RE.pattern)]
    algorithm_version: Annotated[str, Field(pattern=SEMVER_RE.pattern)]
    released: date
    description: str
    calibration: CalibrationMetadata
    shared: SharedPolicy
    categories: dict[ResumeStrengthCategory, CategoryWeight]
    criterion_weighting: Literal["equal_in_category"]
    minimum_coverage: PositiveUnit
    experimental_scoring: list[str] = Field(default_factory=list)
    prerequisites: ResumePrerequisites
    uncertainty: ResumeUncertaintyPolicy
    languages: Annotated[list[Literal["en"]], Field(min_length=1)]
    career_profiles: list[CareerProfile]
    # A value of an older policy is an average of what was evaluated and no minimum.
    compatibility_scoring_versions: Annotated[list[Text], Field(min_length=1)]
    rules: Annotated[list[ResumeRule], Field(min_length=1)]
    excluded_attributes: frozenset[str]

    @model_validator(mode="after")
    def _check(self) -> ResumeStrengthPolicy:
        check_excluded(self.excluded_attributes)
        _complete(self.categories, _C, "categories")
        _complete(self.career_profiles, CareerProfile, "career_profiles")
        check_weight_sum((c.weight for c in self.categories.values()), "resume_strength")
        if self.shared.headline != "documented_minimum" or int(self.algorithm_version[0]) < 3:
            raise ValueError("Resume Strength needs the documented minimum of algorithm 3")
        ids = [r.id for r in self.rules]
        scored = [r for r in self.rules if r.eligibility is _E.SCORING]
        for label, names in (
            ("rule id", ids),
            ("root cause of scored rules", [r.root_cause for r in scored]),
        ):
            if twice := sorted(n for n, k in Counter(names).items() if k > 1):
                raise ValueError(f"{label} used more than once: {twice}")
        if unknown := {i for r in self.rules for i in r.related} - {*ids}:
            raise ValueError(f"related: no such rules: {sorted(unknown)}")
        if wrong := {*self.experimental_scoring} - {r.id for r in scored}:
            raise ValueError(f"experimental_scoring: no scored rules: {sorted(wrong)}")
        counted = {r.category for r in self.rules if r.eligibility in {_E.SCORING, _E.IMPORTED}}
        _complete(counted, _C, "categories without a scored rule")
        if any(r.calibration is not self.calibration.status for r in self.rules):
            raise ValueError("a rule claims another calibration status than its policy")
        return self

    @property
    def scored(self) -> list[ResumeRule]:
        return [r for r in self.rules if r.eligibility is _E.SCORING]


def load_resume_policy(config_dir: Path, version: str) -> ResumeStrengthPolicy:
    """Load and validate a policy. Raises ``ConfigurationError`` on any problem."""
    return load_versioned(config_dir, version, ResumeStrengthPolicy)
