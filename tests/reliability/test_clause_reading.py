"""Step 8.7A: conditions, priorities, lists, ids, CV layouts and evidence read clause by clause.

``new`` is extraction 1.3.0 with matching 1.5.0; ``old`` is 1.2.0 with 1.4.0. The old versions are
kept, so a few tests also state what they did.
"""

from __future__ import annotations

import time
from datetime import date

import pytest
from fastapi.testclient import TestClient
from tests.compatibility.cases import pdf
from tests.versions import EXPERIENCE, RELIABILITY, ROOT, matching_service

from ats_engine.api.app import create_app
from ats_engine.core.config import Environment, Settings
from ats_engine.domain.cv import CandidateProfile
from ats_engine.domain.job import JobDescriptionInput, JobExtractionResult, JobRequirement
from ats_engine.domain.matching import RequirementMatch
from ats_engine.domain.scoring import ScoreResult
from ats_engine.matching.clauses import read_clauses
from ats_engine.matching.service import MatchingService
from ats_engine.scoring.job_match import JobMatchScorer
from ats_engine.scoring.policy import load_scoring_policy

REF = date(2026, 6, 30)


@pytest.fixture(scope="module")
def new() -> MatchingService:
    return matching_service(RELIABILITY)


@pytest.fixture(scope="module")
def old() -> MatchingService:
    return matching_service(EXPERIENCE)


def read(service: MatchingService, text: str) -> JobExtractionResult:
    return service.extraction.extract_job(JobDescriptionInput(text=text), REF)


def needs(service: MatchingService, line: str, head: str = "Requirements") -> list[JobRequirement]:
    return read(service, f"Clerk\n\n{head}\n- {line}\n").profile.requirements


# ------------------------------------------------------------------------------- conditions (§5)
@pytest.mark.parametrize(
    ("line", "condition"),
    [
        ("Terraform, whenever client requirements demand it", "whenever client requirements"),
        ("If working remotely, Docker knowledge is required", "If working remotely"),
        ("Should you work on cloud projects, AWS is needed", "Should you work on cloud projects"),
        ("Subject to customer requirements: Terraform", "Subject to customer requirements"),
        ("Docker, where required by the assignment", "where required by the assignment"),
        ("SAP is mandatory unless you are placed in Galle", "unless you are placed in Galle"),
        ("SQL, provided your team uses it", "provided your team uses it"),
        ("Some projects require Terraform", "Some projects"),
        ("Excel (essential in flagship stores, otherwise optional)", "in flagship stores"),
    ],
)
def test_condition_is_kept(new: MatchingService, line: str, condition: str) -> None:
    (req,) = needs(new, line)
    assert req.condition is not None and condition in req.condition
    assert req.applicability == "unresolved"  # whether it holds is never decided here
    assert req.clause_text.strip("- ") == line


@pytest.mark.parametrize(
    "line",
    [
        "Python for this role",
        "Experience building services for clients with Python",
        "It helps if you have used Python",
        "Python, if possible",
        "Python in an environment where people like to learn",
        "The role requires Python",
    ],
)
def test_no_condition_is_invented(new: MatchingService, line: str) -> None:
    assert [r.condition for r in needs(new, line)] == [None]


def test_condition_covers_only_its_own_part(new: MatchingService) -> None:
    found = {r.canonical_name: r.condition for r in needs(new, "Git; if working remotely, Docker")}
    assert found["Git"] is None and found["Docker"] == "if working remotely"


def test_unread_condition_words_are_reported(new: MatchingService) -> None:
    result = read(new, "Clerk\n\nRequirements\n- Python dependent skills and SQL\n")
    assert all(r.condition or r.uncertainty for r in result.profile.requirements)


# --------------------------------------------------------------------------------- priority (§6)
@pytest.mark.parametrize(
    ("head", "line", "priority"),
    [
        ("Extras", "Tableau", "preferred"),
        ("Could-haves", "Tableau", "preferred"),
        ("What would set you apart", "Tableau", "preferred"),
        ("The must-haves", "Tableau", "required"),
        ("What the role calls for", "Tableau", "required"),
        ("Skills", "Three years of Python", "unspecified"),  # a number is no priority
        ("Requirements", "Knowledge of Tableau is a nice touch", "preferred"),
    ],
)
def test_priority(new: MatchingService, head: str, line: str, priority: str) -> None:
    assert {r.priority.value for r in needs(new, line, head)} == {priority}


def test_conflict_between_heading_and_sentence_is_reported(new: MatchingService) -> None:
    result = read(new, "Clerk\n\nExtras\n- SQL is mandatory\n")
    (req,) = result.profile.requirements
    assert req.priority.value == "required"
    assert any("heading implies" in i.reason for i in result.completeness.unresolved)


def test_requirement_sentence_is_no_heading(new: MatchingService) -> None:
    text = "Clerk\n\nA degree in accounting is required\nExcel is required\n"
    assert {r.category.value for r in read(new, text).profile.requirements} == {
        "education",
        "technical_skill",
    }


# -------------------------------------------------------------------------------------- ids (§13)
def test_ids_follow_the_statement_and_not_its_position(new: MatchingService) -> None:
    a = {r.canonical_name: r.requirement_id for r in needs(new, "Docker, if working remotely")}
    text = "Clerk\n\nRequirements\n- SQL\n- Python\n- Docker, if working remotely\n"
    b = {r.canonical_name: r.requirement_id for r in read(new, text).profile.requirements}
    assert a["Docker"] == b["Docker"] and len(set(b.values())) == 3
    c = {r.canonical_name: r.requirement_id for r in needs(new, "Docker, if travelling")}
    assert c["Docker"] != a["Docker"]
    twice = read(new, "Clerk\n\nRequirements\n- SQL\n- SQL\n").profile.requirements
    assert len({r.requirement_id for r in twice}) == 2


def test_api_accepts_known_ids_and_rejects_others() -> None:
    settings = Settings(_env_file=None, environment=Environment.TEST, **RELIABILITY)  # type: ignore[call-arg,arg-type]
    job = "Clerk\n\nRequirements\n- Excel\n- Docker, if working remotely\n"
    with TestClient(create_app(settings)) as client:
        jobs = client.post("/api/v1/jobs/extract", json={"text": job}).json()
        ids = {r["canonical_name"]: r["requirement_id"] for r in jobs["profile"]["requirements"]}

        def score(applicability: str | None) -> tuple[int, dict[str, object]]:
            data = {"job_description": job}
            if applicability is not None:
                data["applicability"] = applicability
            files = {"file": ("cv.pdf", pdf(), "application/pdf")}
            r = client.post("/api/v1/scoring/job-match", data=data, files=files)
            return r.status_code, r.json()

        assert score(None)[0] == score("{}")[0] == 200
        assert score(f'{{"{ids["Docker"]}": false}}')[0] == 200
        for wrong in ('{"req-002": true}', '{"req-000000000000": true}', "[]", '{"x": 1}'):
            assert score(wrong)[0] in {400, 422}, wrong


# --------------------------------------------------------------------------------------- CVs (§8-10)
def cv(service: MatchingService, text: str) -> CandidateProfile:
    return service.extraction.extract_cv_text(text, REF).profile


def test_month_name_does_not_break_a_skill_list(new: MatchingService) -> None:
    text = "Sam Example\n\nSkills\nDocker (May 2019 to date), Java, Excel\n"
    found = {s.canonical_name for s in cv(new, text).skills}
    assert {"Docker", "Java", "Microsoft Excel"} <= found


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            "Mar 2020 - present\nClerk\nHill Insurance Ltd\n\nJan 2016 - Feb 2020\nCashier\nOak Ltd\n",
            [("Clerk", 2020), ("Cashier", 2016)],
        ),
        (
            "Senior Clerk\nHill Insurance Ltd\n2020 - present\n- Kept the ledger\nPromoted from Clerk, 2017 - 2020\n",
            [("Senior Clerk", 2020), ("Clerk", 2017)],
        ),
        (
            "Warehouse Supervisor, Finch Logistics PLC (2022 - present)\nForklift Operator, same company (2019 - 2022)\n",
            [("Warehouse Supervisor", 2022), ("Forklift Operator", 2019)],
        ),
    ],
)
def test_dates_stay_with_their_job(
    new: MatchingService, body: str, expected: list[tuple[str, int]]
) -> None:
    jobs = cv(new, f"Sam Example\n\nExperience\n{body}").employment
    assert [(j.job_title, j.period.start.year) for j in jobs if j.period and j.period.start] == (
        expected
    )
    assert all(j.employer for j in jobs) and "same company" not in {j.employer for j in jobs}


@pytest.mark.parametrize(
    ("line", "completion"),
    [
        ("BSc Computer Science, Redhill University, 2015 - 2018", "completed"),
        ("Started an MBA at Redhill University in 2024, currently paused", "unknown"),
        ("BSc Computer Science, Redhill University, left after second year", "incomplete"),
        ("Working towards a BSc in Physics, Redhill University", "ongoing"),
    ],
)
def test_a_named_degree_is_not_a_finished_one(
    new: MatchingService, line: str, completion: str
) -> None:
    (edu,) = cv(new, f"Sam Example\n\nEducation\n{line}\n").education
    assert edu.completion_status.value == completion


@pytest.mark.parametrize(
    ("line", "status"),
    [
        ("Certified Scrum Master, 2021", "completed"),
        ("CISSP, exam booked for March 2027", "in_progress"),
        ("ACCA, passed 9 of 13 papers", "in_progress"),
        ("Advanced Life Support, awaiting result", "in_progress"),
        ("First Aid certificate, renewal overdue", "expired"),
    ],
)
def test_certificate_state(new: MatchingService, line: str, status: str) -> None:
    (cert,) = cv(new, f"Sam Example\n\nCertifications\n{line}\n").certifications
    assert cert.certification_status.value == status


# ----------------------------------------------------------------------------- evidence (§11, §12)
def decide(service: MatchingService, statement: str, need: str) -> RequirementMatch:
    text = f"Sam Example\n\nExperience\nOfficer, Hill Ltd\nJan 2018 - Present\n- {statement}\n"
    job = JobDescriptionInput(text=f"Clerk\n\nRequirements\n- Experience with {need}\n")
    (match,) = service.analyze_text(text, job, REF).requirement_matches
    return match


CONFIRMED = (
    ("Ran our Kubernetes clusters for four years", "Kubernetes"),
    ("Hardly a day passed on which I did not write SQL", "SQL"),
    ("Three of us wrote the customer portal in Angular", "Angular"),
    ("I know nothing about Kubernetes, but Docker I use every day", "Docker"),
    ("Goods receipts and returns, all entered in SAP", "SAP"),
    ("Reduced errors to zero using Docker", "Docker"),
)
OPEN = (
    ("Our hosting partner moved everything to Kubernetes", "Kubernetes"),
    ("Checked quantities against the architect's AutoCAD drawings", "AutoCAD"),
    ("Wrote the press release for our new Docker product", "Docker"),
    ("Used the figures from the Power BI report in my own slides", "Power BI"),
    ("Presented Tableau charts that our agency had made", "Tableau"),
    ("Interviewed candidates for React positions", "React"),
    ("Asked the database team for SQL extracts", "SQL"),
)
DENIED = (
    ("With Python I did not have contact until now", "Python"),
    ("Apart from Java, I have used every language you name", "Java"),
    ("I know nothing about Kubernetes, but Docker I use every day", "Kubernetes"),
)
PARTIAL = (
    ("Under supervision, made small corrections to AutoCAD files", "AutoCAD"),
    ("Helped the build engineer with Jenkins now and then", "Jenkins"),
)


@pytest.mark.parametrize(
    ("statement", "need", "status"),
    [
        *((*c, "confirmed") for c in CONFIRMED),
        *((*c, "insufficient_information") for c in OPEN),
        *((*c, "not_evidenced") for c in DENIED),
        *((*c, "partial") for c in PARTIAL),
    ],
)
def test_who_did_what(new: MatchingService, statement: str, need: str, status: str) -> None:
    match = decide(new, statement, need)
    assert match.status.value == status, match.rule_ids
    for e in (*match.cv_evidence, *match.observations):
        assert e.span is None or e.span.start < e.span.end


@pytest.mark.parametrize("name", ["Python", "Kubernetes", "Excel", "SAP", "AutoCAD", "Zorblat"])
def test_the_name_does_not_matter(name: str) -> None:
    """The reader sees a placeholder, so no rule can know a skill or a test sentence by name."""
    for text, kind in (
        (f"Built reports in {name}", "own_practice"),
        (f"I have never opened {name}", "denied"),
        (f"{name} was looked after by another group", "others_work"),
    ):
        at = text.index(name)
        found = read_clauses(text, at, at + len(name))
        assert found is not None and found[0].value == kind, text


@pytest.mark.parametrize(
    "text",
    [
        "not " * 20_000 + "Python",
        "Python " + "that I, who, which " * 5_000,
        "a " * 40_000 + "Python" + " by" * 20_000,
        "(" * 20_000 + "Python" + ")" * 20_000,
    ],
)
def test_reader_is_bounded(text: str) -> None:
    at = text.index("Python")
    t0 = time.perf_counter()
    read_clauses(text, at, at + 6)
    assert time.perf_counter() - t0 < 1.0


@pytest.mark.parametrize(
    "line",
    [
        "if " * 8_000 + "Python",
        "Python, unless " * 2_000,
        "Python (" * 4_000,
        "some projects with " * 2_000 + "require Python",
        "for certain " * 5_000,
        "Python, SQL, " * 2_000,
    ],
)
def test_conditions_are_bounded(new: MatchingService, line: str) -> None:
    # Growth, not speed: a busy computer slows both readings. Twice the text took four times as
    # long (50 s and more) when the reading was quadratic. Processor time leaves other programs out.
    def seconds(text: str) -> float:
        t0 = time.process_time()
        read(new, f"Clerk\n\nRequirements\n- {text}\n")
        return time.process_time() - t0

    half, whole = seconds(line[len(line) // 2 :]), seconds(line)
    assert whole < 3 * half + 0.5
    assert whole < 15.0


# ------------------------------------------------------------------------------- versions (§18, §20)
def score(service: MatchingService, version: str, text: str, job: str) -> ScoreResult:
    policy = load_scoring_policy(ROOT / "config" / "scoring", version)
    found = read(service, job)
    report = service.engine.match(
        service.extraction.extract_cv_text(text, REF), found, REF, cv_text=text, job_text=job
    )
    result = JobMatchScorer().score(found, report, policy)
    assert isinstance(result, ScoreResult)
    return result


def test_scoring_2_7_0_changes_no_formula(old: MatchingService) -> None:
    job = "Clerk\n\nRequirements\n- Excel\n- SQL\n- Docker\nPreferred\n- Tableau\n"
    text = "Sam Example\n\nExperience\nClerk, Hill Ltd, 2019 - 2024\n- Kept accounts in Excel\n"
    a, b = (score(old, v, text, job) for v in ("2.6.0", "2.7.0"))
    assert (a.value, a.bounds, a.contributions) == (b.value, b.bounds, b.contributions)


def test_older_scoring_refuses_new_matching(new: MatchingService) -> None:
    with pytest.raises(ValueError, match="cannot be scored"):
        score(new, "2.6.0", "Sam Example\n\nSkills\nExcel\n", "Clerk\n\nRequirements\n- Excel\n")
