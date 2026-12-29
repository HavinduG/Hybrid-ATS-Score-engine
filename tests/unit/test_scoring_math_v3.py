"""Step 8.8A: algorithm 3.0.0, the documented minimum over all applicable weight.

The expected numbers of ``scoring_math_v1`` were worked out by hand before the formula was written.
Property tests use seeded random criteria (``hypothesis`` is no dependency).
"""

from __future__ import annotations

import itertools
import json
import math
import random
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from ats_engine.core.config import Settings
from ats_engine.core.errors import ConfigurationError
from ats_engine.domain.job import JobDescriptionInput, JobExtractionResult
from ats_engine.domain.scoring import (
    UNRESOLVED,
    Applicability,
    CriterionState,
    MandatoryState,
    ScoreCriterion,
    ScoreResult,
    ScoreStatus,
    ScoreType,
    ValueMeaning,
)
from ats_engine.scoring.aggregation import calculate_score, empty_score
from ats_engine.scoring.job_match import JobMatchScorer, conditional_requirements
from ats_engine.scoring.policy import ScoringPolicy, load_scoring_policy
from ats_engine.scoring.service import load_api_policy
from tests.matching.conftest import REF
from tests.matching.test_job_match_score import CV
from tests.versions import MATHEMATICS, matching_service

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "config" / "scoring"
NEW, OLD = (load_scoring_policy(DIR, v) for v in ("3.0.0", "2.7.0"))
DATA = yaml.safe_load(
    (ROOT / "evaluation/datasets/scoring_math_v1/cases.yaml").read_text(encoding="utf-8")
)
S, J, C = CriterionState, ScoreType.JOB_MATCH, ScoreType.ATS_COMPATIBILITY
CATEGORIES = [c.value for c in NEW.job_match.categories]
SEEDS = pytest.mark.parametrize("seed", range(200))
CLOSE = 1e-9


def one(name: str, category: str, state: str, weight: float = 1.0) -> ScoreCriterion:
    more: dict[str, Any] = {"state": S.EVALUATED}
    if state in {"met", "unmet"}:
        more["credit"] = float(state == "met")
    elif state == "conditional":
        more = {"state": S.UNKNOWN, "applicability_uncertain": True}
    elif state.startswith("open "):
        low, high = map(float, state.removeprefix("open ").split("-"))
        more = {"state": S.UNKNOWN, "min_credit": low, "max_credit": high}
    elif state in {"open", "na", "unsupported", "not_evaluated"}:
        more = {"state": {"open": S.UNKNOWN, "na": S.NOT_APPLICABLE}.get(state) or S(state)}
    else:
        more["credit"] = float(state)
    return ScoreCriterion(
        criterion_id=name, category=category, weight=weight, reason="test", **more
    )


def run(items: list[ScoreCriterion], policy: ScoringPolicy = NEW, **more: Any) -> ScoreResult:
    return calculate_score(J, items, policy, **more)


def near(found: float | None, expected: Any) -> bool:
    if expected == "none" or found is None:
        return expected == "none" and found is None
    return math.isclose(found, expected, abs_tol=1e-8)


# --------------------------------------------------------------- hand-calculated references
@pytest.mark.parametrize(
    ("kind", "case"),
    [
        pytest.param(t, c, id=c["id"][:3])
        for t, k in ((J, "job_match"), (C, "compatibility"))
        for c in DATA[k]
    ],
)
def test_hand_calculated_case(kind: ScoreType, case: dict[str, Any]) -> None:
    rows = [[p.strip() for p in row.split("|")] for row in case["criteria"]]
    items = [one(f"x{i:02}", r[0], r[2], float(r[1])) for i, r in enumerate(rows)]
    result = calculate_score(
        kind,
        items,
        NEW,
        gaps=case.get("gaps", ()),
        uncertain_categories=case.get("uncertain", ()),
        withheld=(ScoreStatus.INSUFFICIENT_INFORMATION, [case["withheld"]])
        if "withheld" in case
        else None,
    )
    want = case["expect"]
    assert (result.status.value, result.value_meaning) == (want["status"], want["meaning"])
    assert near(result.value, want["value"]) and near(
        result.evaluated_only_value, want["evaluated_only"]
    )
    assert result.coverage and near(result.coverage.ratio, want["coverage"])
    known = result.inventory and result.inventory.known_part_bounds
    for found, expected in ((result.bounds, want["bounds"]), (known, want.get("known", "none"))):
        assert (found is None) == (expected == "none")
        if found is not None:
            assert near(found.lower, expected[0]) and near(found.upper, expected[1])
    points = {c.criterion.criterion_id: c.points for c in result.contributions}
    for i, r in enumerate(rows):
        assert near(points[f"x{i:02}"], 0 if r[3] == "-" else float(r[3]))


@pytest.fixture(scope="module")
def score() -> Any:
    service = matching_service(MATHEMATICS)

    def build(*lines: str, policy: ScoringPolicy = NEW, **more: Any) -> ScoreResult:
        text = "Software Engineer\n\nRequirements\n" + "\n".join(f"- {x}" for x in lines)
        job = JobDescriptionInput(text=text)
        needs = service.extraction.extract_job(job, REF)
        return JobMatchScorer().score(needs, service.analyze_text(CV, job, REF), policy, **more)

    return build


@pytest.mark.parametrize("case", DATA["texts"], ids=lambda c: c["id"][:3])
def test_hand_calculated_text(score: Any, case: dict[str, Any]) -> None:
    result, want = score(*case["lines"]), case["expect"]
    assert near(result.value, want["value"]) and result.value_meaning == want["meaning"]
    assert result.coverage and near(result.coverage.ratio, want["coverage"])
    assert result.bounds and near(result.bounds.lower, want["bounds"][0])
    assert near(result.bounds.upper, want["bounds"][1])
    order = (MandatoryState.CONFIRMED, MandatoryState.UNSATISFIED, MandatoryState.UNRESOLVED)
    assert [len(result.mandatory.ids(s)) for s in order] == want["required"]


# ------------------------------------------------------------------------- guarantees
def some(rng: random.Random, states: tuple[str, ...], n: int = 14) -> list[ScoreCriterion]:
    return [
        one(f"x{i}", rng.choice(CATEGORIES), rng.choice(states), rng.choice([0.5, 1.0]))
        for i in range(rng.randint(1, n))
    ]


ANY = ("met", "unmet", "open", "unsupported", "conditional", "na", "0.5", "open 0.25-0.75")


def lower(result: ScoreResult) -> float:
    assert result.bounds is not None
    return result.bounds.lower


@SEEDS
def test_every_result_is_consistent(seed: int) -> None:
    rng = random.Random(seed)
    items = some(rng, ANY)
    result = run(items)
    rng.shuffle(items)
    assert run(items) == result  # order, and repetition
    if result.coverage is None or result.coverage.ratio is None:
        assert result.value is None
        return
    assert sum(c.applied_weight for c in result.contributions) == pytest.approx(1)
    if result.bounds:
        assert 0 <= result.bounds.lower <= result.bounds.upper <= 100
    if result.value is None:
        assert all(c.points == 0 for c in result.contributions)
        return
    assert result.value == pytest.approx(lower(result))  # the headline is the proven minimum
    assert math.fsum(c.points for c in result.contributions) == pytest.approx(result.value)
    rebuilt = [
        100 * c.applied_weight * (c.criterion.min_credit if c.criterion.credit is None
                                  else c.criterion.credit)
        for c in result.contributions
        if c.applied_weight
    ]  # fmt: skip
    assert math.fsum(rebuilt) == pytest.approx(result.value)  # a client can do this too
    assert math.fsum(c.weight for c in result.components) == pytest.approx(1)
    assert math.fsum(c.weighted_points or 0 for c in result.components) == pytest.approx(
        result.value
    )
    if result.coverage.complete:
        assert result.bounds and result.bounds.upper == pytest.approx(result.bounds.lower)
        assert result.value_meaning is ValueMeaning.COMPLETE_SCORE
        assert result.evaluated_only_value == pytest.approx(result.value)
    else:
        assert result.value < 100  # an open criterion with weight always leaves room
        assert result.value_meaning is ValueMeaning.DOCUMENTED_MINIMUM


@SEEDS
def test_losing_information_never_raises_the_minimum(seed: int) -> None:
    rng = random.Random(seed)
    items = some(rng, ("met", "unmet", "open", "0.5"))
    decided = [i for i, c in enumerate(items) if c.state is S.EVALUATED]
    if not decided:
        return
    i = rng.choice(decided)
    old = items[i]
    opened = [*items[:i], one(old.criterion_id, old.category, "open", old.weight), *items[i + 1 :]]
    before, after = run(items), run(opened)
    assert lower(after) <= lower(before) + CLOSE
    assert after.bounds and before.bounds and after.bounds.upper >= before.bounds.upper - CLOSE
    assert before.coverage and after.coverage
    assert (after.coverage.ratio or 0) < (before.coverage.ratio or 0)
    if before.value is not None and after.value is not None:
        assert after.value <= before.value + CLOSE  # the headline itself


def test_the_old_headline_rose_when_a_failure_became_unknown() -> None:
    failed = [one("a", "skills", "met"), one("b", "skills", "unmet")]
    unknown = [failed[0], one("b", "skills", "open")]
    assert [run(x, OLD).value for x in (failed, unknown)] == [50, 100]
    assert [run(x).value for x in (failed, unknown)] == [50, 50]


@SEEDS
def test_better_evidence_never_lowers_the_score(seed: int) -> None:
    rng = random.Random(seed)
    items = some(rng, ("met", "unmet", "open"))
    i = rng.randrange(len(items))
    c = items[i]
    rows = [
        run([*items[:i], one(c.criterion_id, c.category, s, c.weight), *items[i + 1 :]])
        for s in ("unmet", "0.4", "met")
    ]
    assert lower(rows[0]) <= lower(rows[1]) + CLOSE <= lower(rows[2]) + 2 * CLOSE


@SEEDS
def test_bounds_hold_for_every_decision_of_every_condition(seed: int) -> None:
    """Each open condition: does not apply, applies and is met, applies and is not met."""
    rng = random.Random(seed)
    items = some(rng, ("met", "unmet", "conditional", "conditional"), 8)
    result = run(items)
    where = [i for i, c in enumerate(items) if c.applicability_uncertain][:6]
    if len(where) == len(items):
        assert result.bounds is None and result.value is None
        return
    found = []
    for choice in itertools.product(("na", "met", "unmet"), repeat=len(where)):
        case = list(items)
        for i, state in zip(where, choice, strict=True):
            case[i] = one(items[i].criterion_id, items[i].category, state, items[i].weight)
        found.append(run(case))
    values = [b.lower for r in found if (b := r.bounds)] + [
        b.upper for r in found if (b := r.bounds)
    ]
    assert result.bounds
    if len(where) == sum(c.applicability_uncertain for c in items):
        assert min(values) == pytest.approx(result.bounds.lower)
        assert max(values) == pytest.approx(result.bounds.upper)
    assert all(result.bounds.lower - CLOSE <= v <= result.bounds.upper + CLOSE for v in values)


@SEEDS
def test_a_missing_inventory_has_no_headline_and_no_bounds(seed: int) -> None:
    items = some(random.Random(seed), ("met", "unmet", "open"))
    for more in ({"gaps": ["1 page was not read."]}, {"uncertain_categories": CATEGORIES}):
        result = run(items, **more)
        assert (result.value, result.bounds, result.value_meaning) == (None, None, "withheld")
        assert result.inventory and not result.inventory.established and result.inventory.reasons
        known = result.inventory.known_part_bounds
        assert known and known.lower == pytest.approx(lower(run(items)))
        assert all(c.bounds is None for c in result.components)


def test_uncertain_applicability_needs_the_whole_range() -> None:
    raw = one("a", "skills", "conditional").model_dump()
    for change in ({"min_credit": 0.5}, {"max_credit": 0.5}, {"state": S.NOT_APPLICABLE}):
        with pytest.raises(ValidationError, match="uncertain applicability"):
            ScoreCriterion.model_validate({**raw, **change})


def test_a_root_cause_or_requirement_cannot_count_twice() -> None:
    twice = [one("a", "skills", "met"), one("b", "experience", "met")]
    same = [c.model_copy(update={"identity": "skill:python"}) for c in twice]
    with pytest.raises(ValueError, match="skill:python"):
        run(same)


# --------------------------------------------------------------- results without a number
def test_no_job_description_and_no_document() -> None:
    result = JobMatchScorer().score(None, None, NEW)
    assert (result.status, result.value) == (ScoreStatus.NOT_APPLICABLE, None)
    assert result.value_meaning is ValueMeaning.WITHHELD
    assert empty_score(J, ScoreStatus.UNAVAILABLE, "Not read.", OLD).value_meaning is None


def test_a_result_cannot_contradict_its_meaning() -> None:
    raw = run([one("a", "skills", "met"), one("b", "skills", "open")]).model_dump()
    with pytest.raises(ValidationError, match="value_meaning"):
        ScoreResult.model_validate({**raw, "value_meaning": "complete_score"})
    missing = {"established": False, "reasons": ["A page."], "known_part_bounds": None}
    with pytest.raises(ValidationError, match="incomplete inventory"):
        ScoreResult.model_validate({**raw, "inventory": missing})


# ------------------------------------------------------------------------- conditions
# Extraction 1.3.0 reads these as unconditional. All five were seen in the 8.7A test: this shows
# that the regression is closed for them, not how other wordings are read. The rule knows none of
# their words: the extraction reports a rest of the statement that it could not place.
EXPOSED = (
    "Budgeting for any department that has no controller of its own",
    "Power BI once the reporting project begins",
    "Infection control (nurses in the surgical unit only)",
    "Moodle, except at our Kandy campus",
    "MATLAB, though only a few of our projects use it",
)


@pytest.mark.parametrize("line", EXPOSED)
def test_exposed_condition_stays_open(score: Any, line: str) -> None:
    before, after = (score("Python is required", line, policy=p) for p in (OLD, NEW))
    named = [c.criterion for c in after.contributions if c.criterion.applicability_uncertain]
    assert len(named) == 1 and named[0].state in UNRESOLVED and named[0].job.conditional
    ids = after.mandatory.ids(MandatoryState.UNRESOLVED)
    assert ids == [named[0].criterion_id]
    assert not before.mandatory.ids(MandatoryState.UNRESOLVED)
    assert named[0].job.applicability is Applicability.INCOMPLETELY_READ
    assert "SCO-106" in {w.code for w in after.warnings}
    # Whoever knows the answer can give it. The unread words still withhold the headline.
    key = named[0].criterion_id
    for answer, known in ((True, 50), (False, 100)):
        told = score("Python is required", line, applicability={key: answer})
        assert told.value is None and told.inventory.known_part_bounds.lower == known
        assert not any(c.criterion.applicability_uncertain for c in told.contributions)


@pytest.mark.parametrize(
    "line",
    [
        "Not only Selenium but also JUnit",
        "Excel. Only shortlisted candidates will be contacted",
        "Several years of Python",
        "Python for any project",
    ],
)
def test_ordinary_wording_is_not_opened(line: str) -> None:
    service = matching_service(MATHEMATICS)
    text = f"Engineer\n\nRequirements\n- {line}\n"
    job: JobExtractionResult = service.extraction.extract_job(JobDescriptionInput(text=text), REF)
    assert not conditional_requirements(job, NEW.job_match)


# ----------------------------------------------------------------------- versions
def test_only_the_two_new_rules_differ_from_the_previous_policy() -> None:
    old, new = (json.loads(p.model_dump_json()) for p in (OLD, NEW))
    for raw in (old, new):
        del raw["job_match"]["scoring"]["partly_read_statement"]
        for key in ("config_version", "algorithm_version", "released"):
            del raw[key]
        del raw["shared"]["headline"]
    assert new == old


@pytest.mark.parametrize(
    ("algorithm", "headline"), [("2.2.0", "documented_minimum"), ("3.0.0", "evaluated_only")]
)
def test_algorithm_and_headline_belong_together(algorithm: str, headline: str) -> None:
    raw = NEW.model_dump(mode="json")
    raw["algorithm_version"], raw["shared"]["headline"] = algorithm, headline
    with pytest.raises(ValidationError, match=r"shared\.headline"):
        ScoringPolicy.model_validate_json(json.dumps(raw))


def test_startup_refuses_a_matching_version_the_policy_does_not_know() -> None:
    settings = Settings(_env_file=None, **MATHEMATICS)  # type: ignore[arg-type]
    assert load_api_policy(settings).algorithm_version == "3.0.0"
    with pytest.raises(ConfigurationError, match="matching configuration"):
        load_api_policy(settings.model_copy(update={"matching_config_version": "1.0.0"}))
