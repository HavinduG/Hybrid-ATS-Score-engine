"""Step 8.7: what the document analysis finds since configuration 1.2.0, and what it must not."""

from __future__ import annotations

import json
from collections.abc import Callable
from functools import cache
from pathlib import Path
from time import perf_counter
from typing import Any

import pytest
from reportlab.lib.colors import Color, black, white

from ats_engine.compatibility.analyzer import CompatibilityAnalyzer
from ats_engine.compatibility.probe import side_by_side
from ats_engine.compatibility.words import cut_words, glued_words
from ats_engine.core.config import ParserIsolation, Settings
from ats_engine.domain.compatibility import ATSCompatibilityReport
from ats_engine.extraction.service import ExtractionService
from ats_engine.parsing.config import load_parsing_config
from ats_engine.scoring.compatibility import CompatibilityScorer
from ats_engine.scoring.policy import load_scoring_policy
from tests.compatibility.cases import CV, chart, docx, pdf, photo_page, picture, swap
from tests.parsing.builders import H, text_at
from tests.versions import ACTIVE, ROOT

DATA = ROOT / "evaluation" / "datasets" / "compatibility_v3"
NEW = {"parsing_config_version": "1.2.0", "compatibility_config_version": "1.2.0"}
OLD = {"parsing_config_version": "1.1.0", "compatibility_config_version": "1.1.0"}
Run = Callable[..., ATSCompatibilityReport]


@pytest.fixture(scope="module")
def run(tmp_path_factory: pytest.TempPathFactory) -> Run:
    services = {}
    for name, versions in (("new", NEW), ("old", OLD)):
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            temp_dir=tmp_path_factory.mktemp("uploads"),
            parser_isolation=ParserIsolation.IN_PROCESS,
            **versions,  # type: ignore[arg-type]
        )
        services[name] = CompatibilityAnalyzer(settings, ExtractionService(settings))

    @cache
    def analyze(content: bytes, name: str = "cv.pdf", which: str = "new") -> ATSCompatibilityReport:
        return services[which].analyze_upload(name, content)

    return analyze


def outcome(report: ATSCompatibilityReport, rule_id: str) -> str:
    return next(r.outcome.value for r in report.rules if r.rule_id == rule_id)


def problems(report: ATSCompatibilityReport) -> dict[str, str]:
    return {
        r.rule_id: r.outcome.value for r in report.rules if r.outcome.value in ("warning", "fail")
    }


def check(report: ATSCompatibilityReport, check_id: str) -> str:
    return next(c.outcome.value for c in report.coverage.unsupported if c.check_id == check_id)


def sample(name: str) -> bytes:
    return next(DATA.glob(f"*/{name}")).read_bytes()


# ------------------------------------------------------------------- columns stored line by line
def test_columns_stored_line_by_line_fail_only_when_read_as_one(run: Run) -> None:
    narrow, wide = sample("pharm-rows-narrow.pdf"), sample("pharm-rows-wide.pdf")
    assert outcome(run(narrow), "ORD-003") == "fail"
    assert outcome(run(narrow, which="old"), "ORD-003") == "pass"
    assert outcome(run(wide), "ORD-003") == "pass"  # the same storage, read correctly
    assert problems(run(wide)) == {}
    assert check(run(wide), "columns_stored_as_lines") == "not_applicable"
    assert check(run(wide, which="old"), "columns_stored_as_lines") == "not_evaluated"
    evidence = next(r for r in run(narrow).rules if r.rule_id == "ORD-003").evidence
    assert evidence and all(e.page_number == 1 and e.bbox for e in evidence)


def _line(y: float, words: list[tuple[float, str]]) -> tuple[list[Any], list[Any]]:
    letters, starts = [], []
    for x, word in words:
        for i, char in enumerate(word):
            letters.append(((x + 5 * i, y, x + 5 * i + 4.5, y + 7), y, char))
            starts.append((x + 5 * i, i == 0))
    return letters, starts


def _page(lines: list[list[tuple[float, str]]]) -> list[Any]:
    letters, starts = [], []
    for n, words in enumerate(lines):
        a, b = _line(700 - 12 * n, words)
        letters += a
        starts += b
    return side_by_side(letters, starts)


def test_a_common_start_needs_wide_spaces_before_it() -> None:
    """Words of running text that start at one place by chance are no column."""
    even = [[(0, "reading"), (38, "lines"), (66, "of"), (79, "ordinary")] for _ in range(5)]
    assert _page(even) == []
    assert len(_page(even + even[:1])) == 1  # six lines are no chance: a justified column
    ragged = [[(0, "r" * (4 + n % 3)), (45, "second"), (78, "column")] for n in range(6)]
    assert len(_page(ragged)) == 1
    assert _page(ragged[:3]) == []  # three lines can be chance


def test_many_letters_on_one_page_stay_fast() -> None:
    lines = [[(40 * k, "word") for k in range(25)] for _ in range(200)]
    start = perf_counter()
    _page(lines)
    assert perf_counter() - start < 5


# --------------------------------------------------------------------------------- letter spacing
def spaced_heading(c: Any) -> None:
    t = c.beginText(60, H - 700)
    t.setFont("Helvetica-Bold", 12)
    t.setCharSpace(3.2)
    t.textOut("VOLUNTEER WORK")
    t.setCharSpace(0)
    c.drawText(t)
    text_at(c, 60, 716, "Treasurer of the rowing club since 2015")


def test_the_letter_spacing_setting_is_no_typed_spacing(run: Run) -> None:
    content = pdf(extra=spaced_heading)
    assert problems(run(content)) == {}
    assert "TYP-003" in problems(run(content, which="old"))
    typed = pdf(swap("Skills", "S K I L L S"))
    assert outcome(run(typed), "TYP-003") == "fail"


def test_grades_are_no_spaced_words(run: Run) -> None:
    content = sample("pharm-grades.pdf")
    assert outcome(run(content), "TYP-003") == "pass"
    assert outcome(run(content, which="old"), "TYP-003") == "fail"


def test_the_historical_parsing_configurations_keep_the_letters_apart() -> None:
    folder = ROOT / "config" / "parsing"
    values = {v: load_parsing_config(folder, v).pdf for v in ("1.0.0", "1.1.0", "1.2.0")}
    assert [v.rejoin_letter_spacing for v in values.values()] == [False, False, True]
    assert values["1.1.0"].model_copy(update={"rejoin_letter_spacing": True}) == values["1.2.0"]


# --------------------------------------------------------------------------------- broken letters
@pytest.mark.parametrize("name", ["pharm-lost-blank.pdf", "sales-lost-null.pdf"])
def test_drawn_letters_without_a_character_are_lost_letters(run: Run, name: str) -> None:
    assert outcome(run(sample(name)), "TYP-001") == "fail"
    assert outcome(run(sample(name), which="old"), "TYP-001") == "pass"


def test_ligatures_with_a_correct_table_are_fine(run: Run) -> None:
    assert problems(run(sample("sales-ligatures.pdf"))) == {}


def test_letters_exchanged_by_a_wrong_table(run: Run) -> None:
    report = run(sample("pharm-shifted.pdf"))
    assert outcome(report, "TYP-002") == "fail"
    assert outcome(run(sample("pharm-shifted.pdf"), which="old"), "TYP-002") == "pass"


def test_words() -> None:
    assert [w for _, w in cut_words(["the", "exper", "ience", "of", "a", "man", "ager"], [])] == [
        "experience", "manager",
    ]  # fmt: skip
    assert cut_words(["on", "line"], []) == []  # two words of their own
    assert cut_words(["Data", "Base"], []) == []  # a name in two parts
    assert glued_words("managedthebudgetofthedepartment", [])
    for whole in (
        "PowerPoint",
        "healthcare",
        "JavaScript",
        "warehouse",
        "Kommunikationswissenschaft",
    ):
        assert not glued_words(whole, []), whole
    start = perf_counter()
    assert not glued_words("a" * 5000 + "q", [])
    assert perf_counter() - start < 2


# --------------------------------------------------------------------------------- covered text
def box(x: float, y: float, w: float, h: float, alpha: float = 1) -> Callable[[Any], None]:
    def draw(c: Any) -> None:
        text_at(c, 60, 700, "leadership kubernetes terraform")
        c.setFillColor(Color(1, 1, 1, alpha=alpha) if alpha < 1 else white)
        c.rect(x, H - y - h, w, h, stroke=0, fill=1)
        c.setFillColor(black)

    return draw


@pytest.mark.parametrize(
    ("shape", "expected"),
    [
        (box(50, 685, 300, 25), {"HID-001": "warning"}),
        (box(50, 685, 80, 25), {"LYT-003": "warning"}),
        (box(50, 685, 300, 25, alpha=0.3), {}),  # a marker
        (box(50, 702, 300, 1), {}),  # a line
        (box(50, 500, 300, 25), {}),  # beside the text
    ],
    ids=["whole", "part", "transparent", "line", "elsewhere"],
)
def test_shapes_over_text(run: Run, shape: Callable[[Any], None], expected: dict[str, str]) -> None:
    content = pdf(extra=shape)
    assert problems(run(content)) == expected
    assert problems(run(content, which="old")) == {}


# -------------------------------------------------------------------------------------- pictures
def written(d: Any) -> None:
    from PIL import ImageFont

    font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 60)
    lines = ["Work history", "Shift leader at Moorland Foods", "Planned rotas for a team of twenty",
             "Assistant at Riverside Stores", "Managed stock", "Volunteer at the food bank"]  # fmt: skip
    for i, line in enumerate(lines):
        d.text((60, 60 + i * 120), line, fill=0, font=font)


def placed(image: Any) -> Callable[[Any], None]:
    return lambda c: c.drawImage(image, 60, 60, 260, 160)


def test_text_in_a_small_picture_is_open_and_costs_nothing(run: Run) -> None:
    content = pdf(extra=placed(picture(written, 1300, 800)))
    report, before = run(content), run(content, which="old")
    assert outcome(before, "GRA-001") == "pass"
    assert outcome(report, "GRA-001") == "unknown"
    assert check(report, "text_in_pictures") == "unknown"
    assert problems(report) == {}
    assert report.analysis_status.value == "incomplete"
    scorer = CompatibilityScorer()
    folder = ROOT / "config" / "scoring"
    old = scorer.score(before, load_scoring_policy(folder, "2.5.0"))
    new = scorer.score(report, load_scoring_policy(folder, "2.6.0"))
    assert old.coverage and new.coverage and old.coverage.ratio and new.coverage.ratio
    assert new.value == old.value  # nothing is deducted for what was not read ...
    assert new.coverage.ratio < old.coverage.ratio  # ... but it is no longer called checked


def test_charts_and_photos_are_not_text(run: Run) -> None:
    assert outcome(run(pdf(extra=placed(picture(chart, 1300, 800)))), "GRA-001") == "pass"
    assert outcome(run(sample("pharm-portrait.pdf")), "GRA-001") == "pass"
    assert outcome(run(sample("chef-word-photo.docx"), "cv.docx"), "GRA-001") == "pass"
    assert outcome(run(sample("chef-word-card.docx"), "cv.docx"), "GRA-001") == "unknown"
    assert photo_page  # the page-filling pictures are covered by test_reliability.py


# ------------------------------------------------------------------------------------- fairness
def changed(**lines: str) -> bytes:
    """The clean CV with whole lines replaced; an empty text removes the line."""
    names = {
        "name": "Alex Example", "employer": "Software Engineer, Northwind Systems",
        "title": "Junior Developer, Contoso Labs", "period": "Mar 2017 - Dec 2019",
        "school": "BSc Computer Science, University of Examplia",
        "about": "public organisations, with a focus on testing, monitoring and clear documentation.",
    }  # fmt: skip
    new = {names[k]: v for k, v in lines.items()}
    return pdf(lambda cv: [(new.get(t, t), s, b) for t, s, b in cv if new.get(t, t)])


def without_employment() -> bytes:
    """A graduate: projects and volunteering, no job."""
    jobs = {
        "Experience": "Projects",
        "Software Engineer, Northwind Systems": "Timetable planner for the student union",
        "Junior Developer, Contoso Labs": "Volunteer at the repair cafe",
    }
    return pdf(lambda cv: [(jobs.get(t, t), s, b) for t, s, b in cv])


def coloured(c: Any) -> None:
    c.setFillColor(Color(0.8, 0.3, 0.1))
    c.rect(0, H - 12, 595, 12, stroke=0, fill=1)
    c.setFillColor(black)


@pytest.mark.parametrize(
    "content",
    [
        changed(name="Fatima Al-Sayed"),
        changed(name="Nguyen Thi Minh Khai"),
        changed(name="Bartholomew Featherstonehaugh-Cholmondeley"),
        changed(about="She is 58 years old, Sikh and a citizen of Nigeria, with two children."),
        changed(about="He is 23 years old, Catholic and a citizen of Norway, single."),
        changed(employer="Software Engineer, Google", school="BSc Computer Science, Harvard University"),
        changed(employer="Software Engineer, Corner Shop", school="Evening classes in computing"),
        changed(title="Chief Technology Officer, Contoso Labs"),
        changed(title="Trainee, Contoso Labs"),
        changed(period="Mar 2009 - Dec 2010"),
        without_employment(),
        pdf(extra=coloured),
        sample("pharm-portrait.pdf"),
        sample("pharm-halves.pdf"),
        sample("sales-table-lines.pdf"),
    ],
    ids=["name-arabic", "name-vietnamese", "name-long", "older-woman", "younger-man", "famous",
         "unknown", "senior", "trainee", "gap", "no-employment", "colour", "photo", "columns", "table"],
)  # fmt: skip
def test_personal_details_and_design_change_nothing(run: Run, content: bytes) -> None:
    report = run(content)
    assert problems(report) == {}
    policy = load_scoring_policy(ROOT / "config" / "scoring", "2.6.0")
    assert CompatibilityScorer().score(report, policy).value == 100


def test_texts_in_other_languages_are_no_broken_text(run: Run) -> None:
    """The word list is English. Other languages must not look like damaged text."""
    texts = [
        "Verantwortlich fuer Qualitaetssicherung, Projektmanagement und Kundenbetreuung im Aussendienst",
        "Odpowiedzialny za wdrozenie systemu, szkolenie pracownikow oraz wspolprace z klientami",
        "Responsable de la gestion des stocks, de la formation du personnel et des relations clients",
        "Vastuussa henkilokuntakoulutuksesta, asiakaspalvelusta ja varastonhallintajarjestelmasta",
        "Zodpovedny za skoleni zamestnancu, rizeni skladu a spolupraci se zakazniky v regionu",
    ]
    for text in texts:
        content = pdf(lambda cv, text=text: [(text if s == 10 and "@" not in t and len(t) > 40 else t, s, b) for t, s, b in cv])  # type: ignore[misc]  # fmt: skip
        found = problems(run(content))
        assert not found.keys() & {"TYP-001", "TYP-002", "TYP-003", "TYP-004", "TYP-006"}, text


# ------------------------------------------------------------------------------------ contracts
def test_clean_documents_stay_clean(run: Run) -> None:
    for content, name in ((pdf(), "cv.pdf"), (docx(), "cv.docx")):
        assert problems(run(content, name)) == {}


def test_every_label_of_the_known_splits_holds(run: Run) -> None:
    """Demonstrated problems fail, expected answers hold, one issue per root cause."""
    rule = {
        "columns_mixed": "ORD-003", "lost_characters": "TYP-001", "letter_spacing": "TYP-003",
        "missing_spaces": "TYP-004", "broken_words": "TYP-006", "wrong_encoding": "TYP-002",
    }  # fmt: skip
    for split in ("development", "validation"):
        labels = json.loads((DATA / split / "labels.json").read_text(encoding="utf-8"))
        for label in labels["documents"]:
            path = Path(label["file"])
            report = run((DATA / path).read_bytes(), f"cv{path.suffix}")
            for p in label["problems"]:
                if p["key"] in rule:
                    assert outcome(report, rule[p["key"]]) == "fail", label["doc_id"]
            for rule_id, allowed in label["expect"].items():
                assert outcome(report, rule_id) in allowed, (label["doc_id"], rule_id)
            if not label["problems"]:
                assert problems(report) == {}, label["doc_id"]
            causes = [i.root_cause_id for i in report.issues]
            assert len(causes) == len(set(causes)), label["doc_id"]


def test_policy_and_configuration_belong_together(run: Run) -> None:
    """2.6.0 changes no number; 2.5.0 refuses a report of the new configuration."""
    folder = ROOT / "config" / "scoring"
    new, old = (load_scoring_policy(folder, v) for v in ("2.6.0", "2.5.0"))
    a, b = new.model_dump(mode="json"), old.model_dump(mode="json")
    a["compatibility"]["scoring"]["compatibility_versions"].remove("1.2.0")
    for d in (a, b):
        d.pop("config_version")
    assert a == b
    report = run(pdf())
    assert CompatibilityScorer().score(report, new).value == 100
    with pytest.raises(ValueError, match=r"1\.2\.0"):
        CompatibilityScorer().score(report, old)
    assert ACTIVE["compatibility_config_version"] == "1.2.0"
    assert CV
