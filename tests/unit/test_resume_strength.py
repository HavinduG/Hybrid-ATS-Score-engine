"""Phase 9.1A: policy, rule catalogue and arithmetic of Resume Strength.

The decisions are invented to test arithmetic. They are no analysis of a CV. The expected numbers of
``resume_strength_math_v1`` were worked out by hand before the code was written.
"""

from __future__ import annotations

import inspect
import itertools
import math
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from ats_engine.api.app import create_app
from ats_engine.compatibility.analyzer import CompatibilityAnalyzer
from ats_engine.core.config import Environment, ParserIsolation, Settings
from ats_engine.core.errors import ConfigurationError
from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.resume_strength import (
    CareerProfile,
    ResumeStrengthAssessment,
    ResumeStrengthCategory,
    ResumeStrengthContext,
    RuleDecision,
    RuleEligibility,
    RuleProof,
    RuleState,
)
from ats_engine.domain.scoring import (
    CriterionState,
    EvidenceReference,
    ScoreCriterion,
    ScoreResult,
    ScoreStatus,
    ScoreType,
    ValueMeaning,
)
from ats_engine.extraction.service import ExtractionService
from ats_engine.scoring.aggregation import calculate_score, empty_score
from ats_engine.scoring.compatibility import CompatibilityScorer
from ats_engine.scoring.policy import load_scoring_policy
from ats_engine.scoring.resume_policy import ResumeStrengthPolicy, load_resume_policy
from ats_engine.scoring.resume_strength import assess

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "config" / "resume_strength"
RAW = yaml.safe_load((DIR / "v1.0.0.yaml").read_text(encoding="utf-8"))
POLICY = load_resume_policy(DIR, "1.0.0")
SCORING = load_scoring_policy(ROOT / "config" / "scoring", "3.0.0")
CASES = yaml.safe_load(
    (ROOT / "evaluation/datasets/resume_strength_math_v1/cases.yaml").read_text(encoding="utf-8")
)
RULES = {r.id: r for r in POLICY.rules}
SCORED = [r.id for r in POLICY.scored]
CMP = ResumeStrengthCategory.ATS_COMPATIBILITY.value
PLACE = EvidenceReference(source_id="test", span=TextSpan(start=10, end=20))
CLOSE = 1e-6


def decide(rule_id: str, state: str | float) -> RuleDecision:
    if isinstance(state, float):
        return RuleDecision(
            rule_id=rule_id, state=RuleState.MEASURED, share=state, reason="t", evidence=[PLACE]
        )
    found = RuleState({"na": "not_applicable"}.get(state, state))
    presence = RULES[rule_id].proves is RuleProof.PRESENCE
    located = found is (RuleState.MET if presence else RuleState.UNMET)
    evidence = [PLACE] if located else []
    return RuleDecision(rule_id=rule_id, state=found, reason="t", evidence=evidence)


def compatibility(spec: Any = None) -> ScoreResult:
    """A compatibility score made of equal criteria, calculated by the real function."""
    if spec == "unavailable":
        return empty_score(ScoreType.ATS_COMPATIBILITY, ScoreStatus.UNAVAILABLE, "t", SCORING)
    states = {"a": "met"} if spec is None or isinstance(spec, str) else dict(spec)
    states |= {f"other{i}": "met" for i in range(states.pop("others", 0))}
    if spec == "unread_page":
        states = {f"c{i}": "met" if i < 7 else "unmet" for i in range(10)}
    more: dict[str, Any] = {"gaps": ["1 page was not read."]} if spec == "unread_page" else {}
    if spec == "prerequisite":
        more = {"withheld": (ScoreStatus.INSUFFICIENT_INFORMATION, ["too few words"])}
    return calculate_score(
        ScoreType.ATS_COMPATIBILITY,
        [
            ScoreCriterion(
                criterion_id=k,
                category="text_accessibility",
                state=CriterionState.UNKNOWN if v == "unknown" else CriterionState.EVALUATED,
                credit=None if v == "unknown" else float(v == "met"),
                reason="t",
            )
            for k, v in states.items()
        ],
        SCORING,
        category_weights={"text_accessibility": 1.0},
        **more,
    )


def run(case: dict[str, Any]) -> ResumeStrengthAssessment:
    states = dict.fromkeys(SCORED, case.get("all", "met")) | case.get("decisions", {})
    return assess(
        [decide(k, v) for k, v in states.items() if v != "missing"],
        compatibility(case.get("compatibility")),
        ResumeStrengthContext(
            career_profile=case.get("profile", "student_graduate"),
            language=case.get("language", "en"),
            described_entries=case.get("described_entries", 2),
            unread=case.get("unread", []),
        ),
        POLICY,
        analysers=None if case.get("analysers") == "none" else SCORED,
    )


def pair(bounds: Any) -> list[float] | None:
    return [bounds.lower, bounds.upper] if bounds else None


# ------------------------------------------------------------------------------ arithmetic
@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_reference_case(case: dict[str, Any]) -> None:
    score = run(case).score
    assert score.status == case["status"]
    assert score.value == (None if case["value"] is None else pytest.approx(case["value"]))
    assert pair(score.bounds) == (case["bounds"] and pytest.approx(case["bounds"]))
    assert score.coverage
    assert score.coverage.ratio == (
        None if case["coverage"] is None else pytest.approx(case["coverage"])
    )
    assert score.inventory
    assert pair(score.inventory.known_part_bounds) == (
        pytest.approx(case["known"]) if "known" in case else None
    )
    check_parts(score)
    assert run(case).score == score


def check_parts(score: ScoreResult) -> None:
    points = math.fsum(c.points for c in score.contributions)
    assert points == pytest.approx(score.value or 0.0, abs=CLOSE)
    again = 100 * math.fsum(
        c.applied_weight
        * (c.criterion.credit if c.criterion.credit is not None else c.criterion.min_credit)
        for c in score.contributions
        if c.criterion.state is not CriterionState.NOT_APPLICABLE
    )
    if score.value is not None:
        assert score.bounds and score.value == pytest.approx(again)
        assert 0 <= score.bounds.lower == pytest.approx(score.value)
        assert score.value <= score.bounds.upper + CLOSE <= 100 + 2 * CLOSE
        assert (score.value_meaning is ValueMeaning.COMPLETE_SCORE) == (
            score.coverage is not None and score.coverage.complete
        )


@pytest.mark.parametrize("seed", range(150))
def test_losing_information_never_raises_the_minimum(seed: int) -> None:
    rng = random.Random(seed)
    file = {c: rng.choice(["met", "unmet", "unknown"]) for c in ("contact_details", "x", "y", "z")}
    case: dict[str, Any] = {
        "profile": rng.choice([p.value for p in CareerProfile]),
        "compatibility": file,
        "decisions": {i: rng.choice(["met", "met", "unmet", "unknown", "na"]) for i in SCORED},
    }
    before = run(case).score
    check_parts(before)
    assert before.bounds
    for i in SCORED:
        if case["decisions"][i] in {"met", "unmet"}:
            after = run(case | {"decisions": case["decisions"] | {i: "unknown"}}).score
            assert after.bounds and after.bounds.lower <= before.bounds.lower + CLOSE
            assert after.bounds.upper >= before.bounds.upper - CLOSE
    for c, state in file.items():
        if state != "unknown":
            after = run(case | {"compatibility": file | {c: "unknown"}}).score
            assert after.bounds and after.bounds.lower <= before.bounds.lower + CLOSE


# ------------------------------------------------------------------ no number before 9.1E
def test_nothing_is_implemented_and_nothing_has_a_number() -> None:
    assert not POLICY.experimental_scoring  # and so it stays in policy 1.0.0
    result = run({"analysers": "none", "all": "missing"})
    score = result.score
    assert (score.value, score.bounds, score.evaluated_only_value) == (None, None, None)
    assert result.rules_without_analyser == sorted(SCORED) and not result.findings
    own = [c.criterion for c in score.contributions if c.criterion.category != CMP]
    assert {c.state for c in own} == {CriterionState.NOT_EVALUATED}
    assert all(c.credit is None for c in own) and not any(c.points for c in score.contributions)
    with pytest.raises(ValidationError, match="before every scored rule"):
        ResumeStrengthAssessment.model_validate(
            run({}).model_dump() | {"rules_without_analyser": ["RS-ACH-001"]}
        )


def test_one_missing_analyser_is_enough_to_withhold() -> None:
    result = assess(
        [decide(i, "met") for i in SCORED[1:]],
        compatibility(),
        ResumeStrengthContext(language="en", described_entries=1),
        POLICY,
        analysers=SCORED[1:],
    )
    assert result.score.value is None and result.score.status is ScoreStatus.UNAVAILABLE


def test_there_is_no_endpoint() -> None:
    settings = Settings(_env_file=None, environment=Environment.TEST)  # type: ignore[call-arg]
    schema = create_app(settings).openapi()
    assert not [p for p in schema["paths"] if "resume" in p or "strength" in p]


def test_no_job_description_can_enter() -> None:
    assert list(inspect.signature(assess).parameters) == [
        "decisions",
        "compatibility",
        "context",
        "policy",
        "analysers",
    ]
    fields = {*ResumeStrengthContext.model_fields, *RuleDecision.model_fields}
    assert not {f for f in fields if "job" in f or "requirement" in f}
    assert not fields & POLICY.excluded_attributes


# -------------------------------------------------------------------------- input is refused
@pytest.mark.parametrize(
    ("decisions", "message"),
    [
        ([decide(SCORED[0], "met")] * 2, "twice"),
        ([RuleDecision(rule_id="RS-ACH-999", state="met", reason="t")], "no decision"),  # type: ignore[arg-type]
        ([RuleDecision(rule_id="RS-LNG-010", state="met", reason="t")], "no decision"),  # type: ignore[arg-type]
        ([RuleDecision(rule_id="RS-CMP-001", state="met", reason="t")], "no decision"),  # type: ignore[arg-type]
        ([RuleDecision(rule_id="RS-ACH-002", state="met", reason="t")], "names no place"),  # type: ignore[arg-type]
        ([RuleDecision(rule_id="RS-LNG-002", state="unmet", reason="t")], "names no place"),  # type: ignore[arg-type]
        ([decide("RS-ACH-002", 0.5)], "cannot be"),
    ],
)
def test_bad_decisions_are_refused(decisions: list[RuleDecision], message: str) -> None:
    context = ResumeStrengthContext(language="en", described_entries=1)
    with pytest.raises(ValueError, match=message):
        assess(decisions, compatibility(), context, POLICY, analysers=SCORED)


def test_a_rule_without_analyser_cannot_be_decided() -> None:
    context = ResumeStrengthContext(language="en", described_entries=1)
    with pytest.raises(ValueError, match="has no analyser"):
        assess([decide(SCORED[0], "met")], compatibility(), context, POLICY)


def test_hidden_text_and_keyword_piles_are_no_evidence() -> None:
    hidden = ResumeStrengthContext(
        language="en", described_entries=1, ineligible=[TextSpan(start=15, end=40)]
    )
    with pytest.raises(ValueError, match="may not count"):
        assess([decide("RS-EVD-001", "met")], compatibility(), hidden, POLICY, analysers=SCORED)
    # Advice about such a pile may point at it.
    advice = assess(
        [decide("RS-EVD-006", "unmet")], compatibility(), hidden, POLICY, analysers=SCORED
    )
    assert [(f.rule_id, f.scored) for f in advice.findings] == [("RS-EVD-006", False)]


def test_only_a_compatibility_score_of_a_known_policy_is_used() -> None:
    context = ResumeStrengthContext(language="en", described_entries=1)
    old = load_scoring_policy(ROOT / "config" / "scoring", "2.7.0")
    for source, message in (
        (empty_score(ScoreType.JOB_MATCH, ScoreStatus.UNAVAILABLE, "t", SCORING), "needs an ATS"),
        (empty_score(ScoreType.ATS_COMPATIBILITY, ScoreStatus.UNAVAILABLE, "t", old), "2.7.0"),
    ):
        with pytest.raises(ValueError, match=message):
            assess([], source, context, POLICY)


def test_a_policy_calculates_only_its_own_kind_of_score() -> None:
    with pytest.raises(ValueError, match="no rules for"):
        calculate_score(ScoreType.RESUME_STRENGTH, [], SCORING)
    with pytest.raises(ValueError, match="no rules for"):
        calculate_score(ScoreType.JOB_MATCH, [], POLICY)


# ------------------------------------------------------------------- causes and explanations
def test_one_cause_costs_once() -> None:
    result = run(CASES[15])
    assert [e.rule_ids for e in result.score.excluded_findings] == [["RS-CNT-001"]]
    assert not result.score.recommendations
    assert [f.rule_id for f in result.findings] == ["RS-CNT-001"]  # still shown


def test_a_shortfall_has_an_explanation_and_an_action() -> None:
    result = run({"decisions": {"RS-ACH-002": "unmet", "RS-ACH-004": "unmet"}})
    assert [(f.rule_id, f.scored) for f in result.findings] == [
        ("RS-ACH-002", True),
        ("RS-ACH-004", False),
    ]
    assert [r.basis for r in result.score.recommendations] == ["demonstrated_failure", "not_scored"]


# ------------------------------------------------------------------------- real compatibility
@pytest.mark.parametrize(
    "name",
    [
        "examples/scoring/cv.pdf",
        "examples/scoring/cv.docx",
        "evaluation/datasets/compatibility_v3/test/changer-scan-second.pdf",
        "evaluation/datasets/compatibility_v3/test/seller-word-art.docx",
    ],
)
def test_the_real_compatibility_score_carries_over_exactly(name: str) -> None:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        environment=Environment.TEST,
        parser_isolation=ParserIsolation.IN_PROCESS,
        parsing_config_version="1.2.0",
        extraction_config_version="1.3.0",
        compatibility_config_version="1.2.0",
    )
    path = ROOT / name
    report = CompatibilityAnalyzer(settings, ExtractionService(settings)).analyze_upload(
        path.name, path.read_bytes()
    )
    source = CompatibilityScorer().score(report, SCORING)
    result = assess(
        [decide(i, "met") for i in SCORED],
        source,
        ResumeStrengthContext(career_profile="early_career", language="en", described_entries=1),  # type: ignore[arg-type]
        POLICY,
        analysers=SCORED,
    )
    assert result.compatibility.status is source.status
    assert result.compatibility.bounds == source.bounds
    part = next(c for c in result.score.components if c.name == CMP)
    if source.bounds is None:
        assert result.score.value is None and result.score.bounds is None and part.bounds is None
        assert result.score.inventory and not result.score.inventory.established
        return
    assert source.coverage and part.coverage == pytest.approx(source.coverage.ratio)
    assert pair(part.bounds) == pytest.approx(pair(source.bounds))
    assert result.score.value == pytest.approx(75 + 0.25 * source.bounds.lower)
    assert result.score.bounds
    assert result.score.bounds.upper == pytest.approx(75 + 0.25 * source.bounds.upper)


# ------------------------------------------------------------------------------ policy file
def broken(change: Callable[[dict[str, Any]], Any]) -> None:
    raw = yaml.safe_load((DIR / "v1.0.0.yaml").read_text(encoding="utf-8"))
    change(raw)
    ResumeStrengthPolicy.model_validate(raw)


def rule(raw: dict[str, Any], rule_id: str) -> dict[str, Any]:
    return next(r for r in raw["rules"] if r["id"] == rule_id)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda p: p["categories"]["language_and_clarity"].update(weight=0.3), "sum to 1.0"),
        (lambda p: p["categories"].pop("professional_evidence"), "missing"),
        (lambda p: p["categories"].update(other={"weight": 0, "rationale": "x"}), "categories"),
        (lambda p: p["rules"].append(p["rules"][0]), "rule id used more than once"),
        (lambda p: rule(p, "RS-ACH-002").update(root_cause="no_contact"), "root cause"),
        (lambda p: rule(p, "RS-ACH-002").update(related=["RS-ACH-099"]), "no such rules"),
        (lambda p: rule(p, "RS-ACH-002").update(category="language_and_clarity"), "another cat"),
        (lambda p: rule(p, "RS-LNG-008").update(eligibility="scoring"), "cannot be"),
        (lambda p: rule(p, "RS-LNG-010").update(eligibility="scoring"), "cannot be"),
        (lambda p: rule(p, "RS-ACH-002").update(method="human"), "cannot give credit"),
        (lambda p: rule(p, "RS-ACH-002").update(credit_states=["met", "unmet"]), "stay open"),
        (lambda p: rule(p, "RS-ACH-002").update(calibration="calibrated"), "calibration"),
        (lambda p: rule(p, "RS-ACH-002").update(profiles=["unspecified"]), "real profile"),
        (lambda p: rule(p, "RS-ACH-002").pop("limitations"), "Field required"),
        (lambda p: rule(p, "RS-ACH-002").update(points=5), "Extra inputs"),
        (lambda p: p["shared"].update(headline="evaluated_only"), "documented minimum"),
        (lambda p: p["prerequisites"].update(supported_language=False), "True"),
        (lambda p: p.update(languages=["de"]), "en"),
        (lambda p: p["calibration"].update(status="calibrated"), "human-reviewed"),
        (lambda p: p["excluded_attributes"].remove("photo"), "photo"),
        (lambda p: p["career_profiles"].remove("unspecified"), "career_profiles"),
    ],
)
def test_invalid_policies_are_refused(
    change: Callable[[dict[str, Any]], Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        broken(change)


def test_a_missing_version_is_refused() -> None:
    with pytest.raises(ConfigurationError):
        load_resume_policy(DIR, "9.9.9")


def test_weights_are_the_agreed_ones() -> None:
    assert [c.weight for c in POLICY.categories.values()] == [0.30, 0.25, 0.20, 0.15, 0.10]
    assert POLICY.calibration.status == "uncalibrated" and not POLICY.calibration.human_reviewed


def test_deferred_causes_exist_in_the_compatibility_score() -> None:
    assert SCORING.compatibility.scoring
    known = SCORING.compatibility.scoring.criteria
    assert {c for r in POLICY.rules for c in r.defers_to} <= known.keys()
    assert not {r.root_cause for r in POLICY.scored} & known.keys()


def test_rules_of_one_text_are_not_scored_twice() -> None:
    """Two scored rules may read the same words only if the catalogue separates them."""
    scored = {i: RULES[i] for i in SCORED}
    pairs = {
        (a, b)
        for a, b in itertools.permutations(scored, 2)
        if b in scored[a].related and scored[a].category != scored[b].category
    }
    # ACH-001 looks only at entries that have a description, CNT-008 whether they have one.
    assert {frozenset(p) for p in pairs} <= {frozenset({"RS-ACH-001", "RS-CNT-008"})}


def test_the_document_lists_every_rule_as_the_policy_has_it() -> None:
    text = (ROOT / "docs" / "RESUME_STRENGTH_RULE_CATALOG.md").read_text(encoding="utf-8")
    current = load_resume_policy(DIR, "1.1.0")
    for r in current.rules:
        row = next(line for line in text.splitlines() if line.startswith(f"| {r.id} |"))
        cells = [c.strip() for c in row.split("|")]
        assert cells[2] == r.objective and r.eligibility.value in cells and r.phase in cells
        assert r.explanation in text and r.action in text and r.limitations in text
    assert text.count("\n| RS-") == len(current.rules)


def test_advice_never_asks_for_invented_numbers() -> None:
    assert "Never estimate or invent" in RULES["RS-ACH-004"].action
    assert RULES["RS-ACH-004"].eligibility is RuleEligibility.ADVISORY
    assert "number is not needed" in RULES["RS-ACH-002"].explanation
