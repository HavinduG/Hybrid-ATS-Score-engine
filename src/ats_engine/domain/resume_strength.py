"""Resume Strength (phase 9.1): what the third score has of its own.

Criteria, evidence, coverage, bounds, contributions and recommendations are the models of
``domain/scoring.py``. A second set of them would be a second scoring framework.

Phase 9.1A has no analyser: nothing here was derived from a CV, and no value can be given yet.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field, model_validator

from ats_engine.domain.common import DomainModel, NonEmptyStr, UnitInterval
from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.scoring import (
    Credit,
    EvidenceReference,
    ScoreBounds,
    ScoreCriterion,
    ScoreResult,
    ScoreStatus,
    ScoreType,
    ValueMeaning,
)


class ResumeStrengthCategory(StrEnum):
    ACHIEVEMENTS_IMPACT = "achievements_and_impact"
    ATS_COMPATIBILITY = "ats_compatibility"
    LANGUAGE_CLARITY = "language_and_clarity"
    CONTENT_COMPLETENESS = "content_completeness"
    PROFESSIONAL_EVIDENCE = "professional_evidence"


class CareerProfile(StrEnum):
    """Chosen by the user. Never derived from age, names or other personal characteristics."""

    STUDENT_GRADUATE = "student_graduate"
    EARLY_CAREER = "early_career"
    MID_CAREER = "mid_career"
    SENIOR = "senior"
    CAREER_CHANGER = "career_changer"
    UNSPECIFIED = "unspecified"


class RuleClass(StrEnum):
    OBJECTIVE = "objective"  # the text itself decides it
    HEURISTIC = "heuristic"  # depends on context, can be wrong
    ADVISORY = "advisory"  # a matter of opinion or purpose
    UNSUPPORTED = "unsupported"  # cannot be evaluated reliably here


class RuleEligibility(StrEnum):
    # May count once its analyser exists and has passed the test of the evaluation plan.
    SCORING = "scoring"
    IMPORTED = "imported"  # criteria of the existing compatibility score
    EXPERIMENTAL = "experimental"  # shown as such, never counted
    ADVISORY = "advisory"
    NONE = "none"


class EvaluationMethod(StrEnum):
    IMPORTED = "imported"
    DETERMINISTIC = "deterministic"
    LINGUISTIC = "linguistic"
    HUMAN = "human"
    ADVICE = "advice"
    NOT_EVALUABLE = "not_evaluable"


class RuleProof(StrEnum):
    PRESENCE = "presence"  # met: something was found. Then the place must be named
    ABSENCE = "absence"  # met: a fault was not found. Not met: its place must be named


class RuleState(StrEnum):
    MET = "met"
    MEASURED = "measured"  # a counted share, such as 2 of 3 jobs. Never an estimate
    UNMET = "unmet"
    UNKNOWN = "unknown"
    UNSUPPORTED = "unsupported"
    NOT_APPLICABLE = "not_applicable"


class RuleDecision(DomainModel):
    """What an analyser found for one rule."""

    rule_id: NonEmptyStr
    state: RuleState
    share: Credit | None = None  # only if measured
    # Only if unknown: what is already certain and what is still possible, such as 2 to 3 of 4.
    least: Credit = 0.0
    most: Credit = 1.0
    reason: NonEmptyStr
    evidence: list[EvidenceReference] = Field(default_factory=list)
    requires: list[str] = Field(default_factory=list)  # what would decide an open rule
    occurrences: Annotated[int, Field(ge=0)] = 0

    @model_validator(mode="after")
    def _check(self) -> RuleDecision:
        if (self.state is RuleState.MEASURED) != (self.share is not None):
            raise ValueError("a share belongs to a measured decision, and only to it")
        if self.share in {0.0, 1.0}:
            raise ValueError("a share of 0 or 1 is unmet or met")
        if (self.least, self.most) != (0.0, 1.0) and self.state is not RuleState.UNKNOWN:
            raise ValueError("a range belongs to an unknown decision")
        if self.least > self.most:
            raise ValueError("least is above most")
        return self


class ResumeStrengthContext(DomainModel):
    """What an assessment has to know besides the decisions. There is no job description."""

    career_profile: CareerProfile = CareerProfile.UNSPECIFIED
    language: str | None  # None: not known
    # Jobs, projects, studies or voluntary work that the CV describes.
    described_entries: Annotated[int, Field(ge=0)]
    unread: list[str] = Field(default_factory=list)  # parts of the text that are known to miss
    # Hidden text and keyword collections (step 8.3). Nothing in them may support a decision.
    ineligible: list[TextSpan] = Field(default_factory=list)


class ResumeStrengthFinding(DomainModel):
    rule_id: NonEmptyStr
    category: ResumeStrengthCategory
    state: RuleState
    scored: bool  # False: advice or experiment, without any effect on the number
    explanation: NonEmptyStr
    reason: NonEmptyStr
    evidence: list[EvidenceReference] = Field(default_factory=list)
    action: NonEmptyStr
    limitation: NonEmptyStr | None = None


class CompatibilitySource(DomainModel):
    """The compatibility score as it was, next to what the category made of it."""

    status: ScoreStatus
    value: float | None
    value_meaning: ValueMeaning
    coverage: float | None
    bounds: ScoreBounds | None
    config_version: NonEmptyStr


class ResumeStrengthAssessment(DomainModel):
    score: ScoreResult
    career_profile: CareerProfile
    findings: list[ResumeStrengthFinding] = Field(default_factory=list)
    compatibility: CompatibilitySource
    rules_without_analyser: list[str] = Field(default_factory=list)  # scored rules, not checked
    note: str = (
        "About the presentation of the CV. Not about the person, and no probability of an "
        "interview or a job. Statements of a CV are self-reported and were not verified."
    )

    @model_validator(mode="after")
    def _check(self) -> ResumeStrengthAssessment:
        if self.score.score_type is not ScoreType.RESUME_STRENGTH:
            raise ValueError("this is another kind of score")
        if self.rules_without_analyser and (self.score.value, self.score.bounds) != (None, None):
            raise ValueError("no value and no bounds before every scored rule has an analyser")
        return self


class CategoryAssessment(DomainModel):
    """One category alone, for diagnosis. It is no score of the CV, and no endpoint returns it."""

    category: ResumeStrengthCategory
    weight: UnitInterval  # in the complete score, which does not exist yet
    config_version: NonEmptyStr
    # 0 to 100 within the category: what is certain, and what is possible. None: not assessed.
    bounds: ScoreBounds | None = None
    coverage: UnitInterval | None = None  # share of the weight that was decided
    criteria: list[ScoreCriterion] = Field(default_factory=list)
    findings: list[ResumeStrengthFinding] = Field(default_factory=list)
    not_assessed: list[str] = Field(default_factory=list)  # reasons
    note: str = (
        "Experimental and uncalibrated: tested with synthetic text only. One category of five, "
        "about the wording of the CV and not about the person. Statements are self-reported "
        "and were not verified."
    )


# ------------------------------------------------------------------ described work (phase 9.1B)


class ActivityReading(StrEnum):
    CONCRETE = "concrete"  # says what was done, and to what
    VAGUE = "vague"
    NONE = "none"  # no activity of the person
    UNCLEAR = "unclear"  # not understood: neither credit nor fault


class ContributionReading(StrEnum):
    OWN = "own"
    ASSISTED = "assisted"  # helped somebody: a contribution of its own
    TEAM = "team"  # "we", or a passive without a person: the own part is not stated
    OTHERS = "others"  # a company, a colleague, a supplier
    NOT_DONE = "not_done"  # planned, denied, being learned, or only attended
    NONE = "none"
    UNCLEAR = "unclear"


class OutcomeReading(StrEnum):
    QUALITATIVE = "qualitative"
    QUANTIFIED = "quantified"
    INTENDED = "intended"  # a purpose, a plan or an expected effect
    NONE = "none"
    UNCLEAR = "unclear"


class QuantityKind(StrEnum):
    BEFORE_AFTER = "before_after"
    PERCENTAGE = "percentage"
    MONEY = "money"
    TIME = "time"
    COUNT = "count"


class StatedQuantity(DomainModel):
    """A figure exactly as written. Units and baselines that are not written stay unknown."""

    kind: QuantityKind
    values: Annotated[list[float], Field(min_length=1, max_length=2)]
    unit: str | None = None
    span: TextSpan  # in the text of the CV
    # False: scope, such as the size of a team. True: belongs to a stated result.
    result: bool = False


class DescribedStatement(DomainModel):
    """One statement of a CV about work. Positions only, no text of the CV."""

    span: TextSpan
    record_id: str | None = None
    section: str | None = None
    activity: ActivityReading
    contribution: ContributionReading
    outcome: OutcomeReading
    action: TextSpan | None = None
    object: TextSpan | None = None  # where a specific object is named
    outcome_at: TextSpan | None = None  # the words that state the result
    quantities: list[StatedQuantity] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)  # codes, see docs/ACHIEVEMENT_ANALYSIS.md
    # Hidden, a pile of keywords, a repetition or a template: shown here, never evidence.
    excluded: str | None = None

    @property
    def is_own(self) -> bool:
        return self.contribution in {ContributionReading.OWN, ContributionReading.ASSISTED}
