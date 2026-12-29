"""Generate the step 8.7 document set: layouts, coverings, spacing, encoding, pictures, DOCX parts.

    .\\.venv\\Scripts\\python.exe evaluation\\tools\\generate_document_analysis_dataset.py development

Labels state what this file PUT INTO a document; none was made by running the engine. Files and
labels are synthetic and written by the author of the engine. The label fields are those of
``generate_compatibility_diagnostic.py`` (compatibility_v2). In addition:

``limit``   the problem really is in the file, and the documentation says that it is not found
``layout``  whether the reading order of the file is counted in the reading-order accuracy

``verify`` checks with other means than the engine that each file has the intended defect.
"""

from __future__ import annotations

import argparse
import itertools
import json
import unicodedata
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import generate_compatibility_dataset as v1
import generate_compatibility_diagnostic as v2
from generate_compatibility_dataset import (
    DOCX,
    HIDDEN,
    OTHER,
    SIDEBAR_ORDER,
    Canvas,
    Color,
    Flow,
    Group,
    H,
    Item,
    Spec,
    Style,
    W,
    add,
    concrete,
    every,
    flat,
    font,
    next_page,
    one_column,
    pdf,
    risk,
    scan,
    then,
    without,
    word,
)
from PIL import Image, ImageDraw
from reportlab.pdfbase import ttfonts

OUT = Path(__file__).resolve().parents[1] / "datasets" / "compatibility_v3"
VERSION = "3.0.0"
Draw = v1.Draw
WHITE = Color(1, 1, 1)


# ---------------------------------------------------------------------- people not in personas_v2
def person(name: str, mail: str, summary: str, jobs: list[tuple[str, str, list[str]]],
           study: list[tuple[str, str]], skills: list[str], more: str = "") -> dict[str, v1.Cv]:  # fmt: skip
    """Jobs as (title, period, bullets). Without jobs there is no experience section."""
    work = [Item("heading", "Experience")]
    for title, period, bullets in jobs:
        work += [Item("title", title), Item("date", period), *(Item("bullet", b) for b in bullets)]
    parts = {
        "name": [Item("name", name)],
        "contact": [Item("contact", f"{mail}@example.com | +44 20 7946 0{len(name) * 37 % 900 + 100}")],
        "summary": [Item("heading", "Summary"), Item("body", summary)],
        "experience": work if jobs else [],
        "projects": [Item("heading", "Projects"), Item("bullet", more)] if more else [],
        "education": [Item("heading", "Education"), *(Item(r, t) for a, b in study for r, t in (("title", a), ("date", b)))],
        "skills": [Item("heading", "Skills"), *(Item("body", s) for s in skills)],
    }  # fmt: skip
    return {k: v for k, v in parts.items() if v}


PEOPLE = {
    "graduate": person(
        "Imani Falk", "imani.falk",
        "Computer science graduate looking for a first position in software development, with practice in web services from study projects.",
        [], [("BSc Computer Science, University of Westmoor", "2021 - 2024")],
        ["Python", "JavaScript", "SQL", "Git"],
        "Built a timetable planner for the student union that is used by nine clubs every week.",
    ),
    "software": person(
        "Tomasz Verhoeven", "tomasz.verhoeven",
        "Software engineer who builds and operates payment services in small teams and cares about readable code.",
        [("Senior Software Engineer, Larch Payments", "Mar 2020 - Present",
          ["Designed the refund service that handles forty thousand requests per day.",
           "Reduced the time of a release from two days to one hour with automated tests.",
           "Introduced code reviews and a shared style guide for three teams."]),
         ("Software Engineer, Copperfield Travel", "Jul 2016 - Feb 2020",
          ["Developed the booking interface for partner agencies in five countries.",
           "Moved the reporting jobs from a single server to a message queue."])],
        [("MSc Software Engineering, Thornbury Institute", "2014 - 2016")],
        ["Java", "Kotlin", "PostgreSQL", "Kafka", "Docker"],
    ),
    "devops": person(
        "Aroha Lindqvist", "aroha.lindqvist",
        "Platform engineer with a background in system administration and a strong interest in reliable deployments.",
        [("DevOps Engineer, Northgate Media", "Jan 2019 - Present",
          ["Operated twelve Kubernetes clusters for the streaming platform.",
           "Wrote Terraform modules that every product team uses for its own services.",
           "Halved the number of night alerts by removing checks without consequences."]),
         ("System Administrator, City Library Service", "May 2014 - Dec 2018",
          ["Maintained ninety servers and the backup of all branch offices.",
           "Automated the monthly updates with Ansible."])],
        [("BSc Information Systems, Harrow Vale College", "2010 - 2014")],
        ["Kubernetes", "Terraform", "Ansible", "Linux", "Prometheus"],
    ),
    "office": person(
        "Beatriz Okonjo", "beatriz.okonjo",
        "Office administrator who keeps calendars, travel and supplier contracts in order for a team of thirty people.",
        [("Office Administrator, Dunmore Legal Services", "Sep 2018 - Present",
          ["Organised the relocation of the office without a day of interruption.",
           "Prepared the monthly expense report for four partners.",
           "Answered client calls and arranged appointments in two languages."]),
         ("Receptionist, Harbour Dental Practice", "Feb 2015 - Aug 2018",
          ["Welcomed patients and managed the appointment book.",
           "Ordered consumables and checked deliveries."])],
        [("Diploma in Business Administration, Westfield College", "2013 - 2015")],
        ["Calendar management", "Travel planning", "Bookkeeping", "Minute taking"],
    ),
    "nurse": person(
        "Farid Castellanos", "farid.castellanos",
        "Registered nurse with experience on surgical wards and in the training of new colleagues.",
        [("Staff Nurse, St. Brannoc Hospital", "Oct 2017 - Present",
          ["Cared for up to eight patients per shift after abdominal operations.",
           "Trained eleven new nurses in wound care and safe handling of medicines.",
           "Took part in the audit of hand hygiene on four wards."]),
         ("Nurse, Eastbrook Care Home", "Aug 2014 - Sep 2017",
          ["Planned the daily care of twenty residents together with their families."])],
        [("BSc Nursing, University of Eastmere", "2011 - 2014")],
        ["Wound care", "Medication administration", "Patient education", "Documentation"],
    ),
    "changer": person(
        "Ngozi Halvorsen", "ngozi.halvorsen",
        "Former secondary school teacher who now works with data and enjoys to explain results to people without a technical background.",
        [("Junior Data Analyst, Fernhill Energy", "Feb 2023 - Present",
          ["Built the weekly dashboard on electricity use for the operations team.",
           "Checked the quality of meter data and documented every correction."]),
         ("Mathematics Teacher, Ashdown School", "Sep 2012 - Jul 2022",
          ["Taught mathematics to classes of thirty pupils between eleven and sixteen years.",
           "Led the timetable group and planned the examinations of the whole school."])],
        [("BSc Mathematics, University of Eastmere", "2008 - 2011")],
        ["SQL", "Excel", "Power BI", "Statistics"],
    ),
    "site": person(
        "Marek Oduya", "marek.oduya",
        "Civil engineer for road and bridge projects from first survey to handover.",
        [("Site Engineer, Calder Bridgeworks", "Apr 2018 - Present",
          ["Supervised the repair of six road bridges with crews of up to forty people.",
           "Checked reinforcement drawings and approved concrete deliveries.",
           "Reported progress and cost to the client every two weeks."]),
         ("Graduate Engineer, Holm Survey Partners", "Sep 2015 - Mar 2018",
          ["Measured and documented ground conditions for new access roads."])],
        [("BEng Civil Engineering, Thornbury Institute", "2011 - 2015")],
        ["AutoCAD", "Site supervision", "Concrete testing", "Cost control"],
    ),
}  # fmt: skip


_persona = v1.content


def content(profile: str, index: int, style: Style) -> dict[str, v1.Cv]:
    """The people above by name, all others from personas_v2."""
    if profile not in PEOPLE:
        return _persona(profile, index, style)
    dash = v1.every("date", lambda text: text.replace(" - ", style.dash))
    return dash(PEOPLE[profile])  # type: ignore[no-any-return]


v1.content = content


# ---------------------------------------------------------------------- layouts
def halves(gap: float = 24, share: float = 0.5, right_first: bool = False) -> Draw:
    """Name on top, then two columns of any width with a clear space between them."""

    def draw(c: Canvas, s: Spec) -> None:
        room = W - 80 - gap
        Flow(c, s.style, 40, W - 80, 30).put(flat(s.parts, "name", "contact"))
        left = [n for n in ("summary", "experience", "projects") if n in s.parts]
        right = [n for n in ("education", "skills", "certifications", "languages") if n in s.parts]
        steps = [(40.0, room * share, left), (40 + room * share + gap, room * (1 - share), right)]
        for x, width, names in reversed(steps) if right_first else steps:
            Flow(c, s.style, x, width, 95).put(flat(s.parts, *names))

    return draw


def lines_in_rows(gap: float) -> Draw:
    """Two columns that share their baselines; the file stores row after row, left then right."""

    def draw(c: Canvas, s: Spec) -> None:
        width = (W - 80 - gap) / 2
        face, bold = font(s.style.font), font(s.style.bold)
        Flow(c, s.style, 40, W - 80, 30).put(flat(s.parts, "name", "contact"))
        sides = []
        for names in (
            ("summary", "experience"),
            ("education", "skills", "certifications", "languages"),
        ):
            rows = []
            for i in flat(s.parts, *(n for n in names if n in s.parts)):
                f = bold if i.role in v1.SIZES else face
                text = f"{s.style.bullet} {i.text}" if i.role == "bullet" else i.text
                rows += [("", f)] * (i.role == "heading" and bool(rows))
                rows += [(line, f) for line in Flow._wrap(text, f, 9.5, width)]
            sides.append(rows)
        for n in range(max(map(len, sides))):
            for x, rows in zip((40, 40 + width + gap), sides, strict=True):
                if n < len(rows) and rows[n][0]:
                    c.setFont(rows[n][1], 9.5)
                    c.drawString(x, H - 110 - n * 13, rows[n][0])

    return draw  # fmt: skip


def dense_pair(gap: float, rows_first: bool = True) -> Draw:
    """Two paragraphs side by side with hardly any space, inside a normal CV."""
    return v1.columns_side_by_side(rows_first, gap)


def three_lists(c: Canvas, s: Spec) -> None:
    """One column, then three short lists with their own headings next to each other."""
    y = Flow(c, s.style, 48, W - 96).put(flat(s.parts, "name", "contact", "summary", "experience")).y + 20  # fmt: skip
    for i, name in enumerate(("education", "skills", "languages")):
        Flow(c, s.style, 48 + i * 175, 150, y).put(s.parts[name])


def two_pages(first: Draw, *second: str) -> Draw:
    """The second page has another layout: one wide column."""

    def draw(c: Canvas, s: Spec) -> None:
        first(c, replace(s, parts={k: v for k, v in s.parts.items() if k not in second}))
        c.showPage()
        Flow(c, s.style, 56, W - 112).put(flat(s.parts, *second))

    return draw


def period_table(lines: bool) -> Draw:
    """Period and entry in two aligned columns, as in many European CVs."""

    def draw(c: Canvas, s: Spec) -> None:
        flow = Flow(c, s.style, 56, W - 112).put(flat(s.parts, "name", "contact", "summary"))
        flow.put(s.parts["experience"][:1])
        y, items = flow.y + 6, s.parts["experience"][1:]
        rows: list[tuple[str, list[str]]] = []
        for i in items:
            if i.role == "title":
                rows.append(("", [i.text]))
            elif i.role == "date":
                rows[-1] = (i.text, rows[-1][1])
            else:
                rows[-1][1].extend(Flow._wrap(i.text, font(s.style.font), 9.5, 350))
        for period, texts in rows:
            top = y
            for n, text in enumerate(texts):
                y += 13
                c.setFont(font(s.style.bold if n == 0 else s.style.font), 9.5)
                c.drawString(180, H - y, text)
            c.setFont(font(s.style.font), 9.5)
            c.drawString(62, H - top - 13, period)
            y += 6
            if lines:
                for a, b in ((56, 172), (172, W - 50)):
                    c.rect(a, H - y, b - a, y - top, stroke=1, fill=0)
        flow.y = y + 4
        flow.put(flat(s.parts, *(n for n in ("education", "skills", "languages") if n in s.parts)))

    return draw


def coloured_sidebar(c: Canvas, s: Spec) -> None:
    """White text on a dark left column, as in many templates."""
    c.setFillColor(Color(0.13, 0.2, 0.3))
    c.rect(0, 0, 190, H, stroke=0, fill=1)
    side = Flow(c, s.style, 24, 150, 90)
    side.colour = WHITE
    side.put(flat(s.parts, *(n for n in ("contact", "skills", "languages") if n in s.parts)))
    Flow(c, s.style, 214, W - 250, 34).put(
        flat(s.parts, *(n for n in ("name", "summary", "experience", "projects", "education") if n in s.parts))
    )  # fmt: skip


COLOURED = ("contact", "skills", "languages", "name", "summary", "experience", "projects", "education")  # fmt: skip


# ---------------------------------------------------------------------- coverings
def shape(x: float, y: float, w: float, h: float, colour: Color = WHITE) -> Draw:
    """A filled rectangle; ``y`` is the distance of its top from the top of the page."""

    def draw(c: Canvas, s: Spec) -> None:
        c.saveState()
        c.setFillColor(colour)
        c.rect(x, H - y - h, w, h, stroke=0, fill=1)
        c.restoreState()

    return draw


def marked_and_underlined(c: Canvas, s: Spec) -> None:
    """A transparent marker and thin lines over finished text: normal decoration."""
    c.saveState()
    c.setFillColor(Color(1, 0.9, 0.2, alpha=0.35))
    c.rect(50, H - 200, 320, 40, stroke=0, fill=1)
    c.restoreState()
    c.setFillColor(Color(0.2, 0.3, 0.6))
    for y in (99, 176, 258):
        c.rect(56, H - y, W - 112, 0.8, stroke=0, fill=1)


# ---------------------------------------------------------------------- typography
def tracked(space: float, *roles: str) -> Draw:
    """Wide letters by the character-spacing setting: the words are stored whole."""

    def draw(c: Canvas, s: Spec) -> None:
        flow = Flow(c, s.style, 56, W - 112)
        for i in s.items:
            if i.role not in roles:
                flow.put([i])
                continue
            size = v1.SIZES.get(i.role, 9.5)
            flow.y += size * 1.35 + 10
            t = c.beginText(56, H - flow.y)
            t.setFont(font(s.style.bold), size)
            t.setCharSpace(space)
            t.textOut(i.text.upper())
            t.setCharSpace(0)
            c.drawText(t)

    return draw


def justified(c: Canvas, s: Spec) -> None:
    """Body text stretched to both edges by wider spaces between words."""
    flow, face = Flow(c, s.style, 56, W - 112), font(s.style.font)
    for i in s.items:
        if i.role not in ("body", "bullet"):
            flow.put([i])
            continue
        lines = Flow._wrap(i.text, face, 9.5, W - 160)
        for n, line in enumerate(lines):
            flow.y += 13
            words = line.split()
            room = W - 160 - sum(c.stringWidth(w, face, 9.5) for w in words)
            gap = room / max(1, len(words) - 1) if n < len(lines) - 1 else 2.6
            x = 56.0
            c.setFont(face, 9.5)
            for w in words:
                c.drawString(x, H - flow.y, w)
                x += c.stringWidth(w, face, 9.5) + gap


LIGATURES = {"ffi": "\ufb03", "ff": "\ufb00", "fi": "\ufb01", "fl": "\ufb02", "ti": "\ufb01"}


def joined(text: str) -> str:
    for plain in ("ffi", "ff", "fi", "fl"):
        text = text.replace(plain, LIGATURES[plain])
    return text


def recoded(build: Callable[[Spec], bytes], change: Callable[[int], int]) -> Callable[[Spec], bytes]:  # fmt: skip
    """Glyphs as normal, but the table from glyphs to characters is changed."""

    def run(s: Spec) -> bytes:
        original = ttfonts.makeToUnicodeCMap
        ttfonts.makeToUnicodeCMap = lambda name, subset: original(name, [change(c) for c in subset])
        try:
            return build(s)
        finally:
            ttfonts.makeToUnicodeCMap = original

    return run


def ligatures_as(code: int) -> Callable[[int], int]:
    return lambda c: code if 0xFB00 <= c <= 0xFB06 else c


def shifted(by: int) -> Callable[[int], int]:
    """Every letter becomes another letter, as with a wrong font table."""

    def change(c: int) -> int:
        for first in (65, 97):
            if first <= c < first + 26:
                return first + (c - first + by) % 26
        return c

    return change


def pieces(text: str) -> str:
    """Long words fall into two parts of three or more letters."""
    return " ".join(f"{w[: len(w) // 2]} {w[len(w) // 2 :]}" if len(w) > 7 and w.isalpha() else w for w in text.split())  # fmt: skip


def glued(text: str) -> str:
    """Two of three spaces are missing."""
    words = text.split()
    return "".join(w + (" " if i % 3 == 2 else "") for i, w in enumerate(words)).strip()


FI_WORDS = "Certified first aider with an efficient filing system for office files and reflective profiles."


def with_line(part: str, text: str, role: str = "body") -> Any:
    return lambda parts: {k: [*v, Item(role, text)] if k == part else v for k, v in parts.items()}


def both(*edits: Any) -> Any:
    def edit(parts: Any) -> Any:
        for e in edits:
            parts = e(parts)
        return parts

    return edit


# ---------------------------------------------------------------------- pictures
def card(lines: list[str], size: tuple[int, int] = (900, 420), frame: bool = False) -> Image.Image:
    im = Image.new("RGB", size, (250, 250, 248))
    d = ImageDraw.Draw(im)
    if frame:
        d.rectangle((12, 12, size[0] - 12, size[1] - 12), outline=(150, 120, 40), width=6)
    step = (size[1] - 60) // len(lines)
    for i, line in enumerate(lines):
        d.text((60, 36 + i * step), line, fill=25, font=v2.face("arial", min(34, step - 8)))
    return im


WORK_CARD = ["Work history", "Shift leader at Moorland Foods, 2016 - 2019", "Planned rotas for a team of twenty",
             "Assistant at Riverside Stores, 2013 - 2016", "Managed stock and deliveries", "Volunteer at the food bank since 2012"]  # fmt: skip
CERTIFICATE = ["Certificate of completion", "This is to certify that the holder", "has completed the course in",
               "workplace health and safety", "with distinction", "Westfield College, June 2022"]  # fmt: skip
CONTACT_CARD = ["leila.example@example.com"]


def small(image: Image.Image, x: float, y: float, w: float) -> Draw:
    return v2.placed(image, x, y, w, w * image.height / image.width)


def docx_picture(image: Image.Image, width_cm: float) -> v1.Change:
    def change(d: Any, s: Spec) -> None:
        import io

        from docx.shared import Cm

        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        buffer.seek(0)
        d.add_paragraph().add_run().add_picture(buffer, Cm(width_cm))

    return change


def body(*names: str) -> Draw:
    return lambda c, s: Flow(c, s.style, 56, W - 112).put(flat(s.parts, *(n for n in names if n in s.parts))) and None  # fmt: skip


S = Spec
TWO = {"columns": 2}
HALVES = ("name", "contact", "summary", "experience", "projects", "education", "skills", "certifications", "languages")  # fmt: skip
MIXED = ("sections", "dates", "stored_order", "contact_missing", "contact_unreadable")
LOST_SIDE = ("sections", "special_characters", "dates")
IN_PICTURE = {"expect": {"GRA-001": ["unknown"], "TEXT-002": ["pass"]}, "checks": {"text_in_pictures": "unknown"}}  # fmt: skip
SHORT = without("certifications", "languages")
Extra = dict[str, Any]

SET: tuple[tuple[Group, dict[str, Extra]], ...] = (
    # ================================================================== development
    (Group("development", "pharm", 701, Style("calibri", "calibrib"), (
        S("plain", pdf(one_column)),
        S("halves", pdf(halves()), features=TWO, order=HALVES, controls=("two columns",)),
        S("rows_wide", pdf(lines_in_rows(26)), features=TWO, order=HALVES, controls=("columns stored line by line, clear space",)),
        S("rows_narrow", pdf(dense_pair(3.5)), edit=without("certifications"), other=OTHER, features=TWO, problems=(concrete("columns_mixed"),), consequences=MIXED),
        S("period_table", pdf(period_table(False)), edit=without("certifications"), controls=("unruled table",)),
        S("covered", pdf(then(one_column, add(HIDDEN, 56, 800), shape(50, 786, 460, 20))), problems=(risk("hidden_text"),)),
        S("half_covered", pdf(then(one_column, shape(230, 135, 330, 60, Color(0.85, 0.9, 1)))), problems=(risk("overlap"),)),
        S("marker", pdf(then(one_column, marked_and_underlined)), controls=("marker", "underline")),
        S("tracked", pdf(tracked(3.2, "heading")), controls=("letter spacing setting",)),
        S("typed_spacing", pdf(one_column), edit=every("heading", v1.spaced), problems=(concrete("letter_spacing"),), consequences=("sections",)),
        S("grades", pdf(one_column), edit=with_line("education", "School grades: A B A A B in five subjects, licence classes B C D E"), controls=("single letters",)),
        S("lost_blank", recoded(pdf(one_column), ligatures_as(32)), edit=both(with_line("experience", FI_WORDS, "bullet"), every("bullet", joined)), problems=(concrete("lost_characters"),), consequences=LOST_SIDE),
        S("pieces", pdf(one_column), edit=both(every("bullet", pieces), every("body", pieces)), problems=(concrete("broken_words"),), consequences=("sections",)),
        S("glued", pdf(one_column), edit=every("bullet", glued), problems=(concrete("missing_spaces"),)),
        S("shifted", recoded(pdf(one_column), shifted(3)), problems=(concrete("wrong_encoding"),), consequences=("sections", "contact_missing", "contact_unreadable", "lost_characters")),
        S("work_picture", pdf(then(one_column, small(card(WORK_CARD), 56, 665, 300))), features={"images": 1}),
        S("certificate_picture", pdf(then(one_column, small(card(CERTIFICATE, frame=True), 330, 600, 200))), features={"images": 1}),
        S("portrait", pdf(then(one_column, small(v2.portrait(4), 480, 24, 62))), features={"images": 1}, controls=("photo",)),
        S("chart", pdf(then(one_column, small(v2.line_chart(3), 60, 665, 240))), features={"images": 1}, controls=("chart",)),
    )), {
        "work_picture": IN_PICTURE,
        "certificate_picture": IN_PICTURE,
        "portrait": {"expect": {"GRA-001": ["pass"]}},
        "tracked": {"expect": {"TYP-003": ["pass"], "STR-001": ["pass"]}},
        "covered": {"expect": {"HID-001": ["warning"]}},
        "period_table": {"dates_first": True},
    }),
    (Group("development", "chef", 702, Style("arial", "arialbd"), (
        S("word_plain", word(), DOCX),
        S("word_card", word(docx_picture(card(WORK_CARD), 9)), DOCX, features={"images": 1}),
        S("word_photo", word(docx_picture(v2.portrait(7), 3)), DOCX, features={"images": 1}, controls=("photo",)),
        S("word_box", word(v1.text_box("contact"), skip=("contact",)), DOCX, problems=(risk("text_in_boxes"),), features={"text_boxes": True}),
        S("word_note", word(), DOCX, problems=(concrete("text_in_notes"),), package=v1.footnote("Head of a kitchen in Lyon from 2009 until 2012.")),
        S("word_hidden", word(v1.extra_run(HIDDEN, hidden=True)), DOCX, problems=(risk("hidden_text"),)),
        S("word_columns", word(v1.two_column_section), DOCX, features=TWO, controls=("two columns",)),
    )), {
        "word_card": {"expect": {"GRA-001": ["unknown"]}, "checks": {"text_in_pictures": "unknown"}},
        "word_photo": {"expect": {"GRA-001": ["pass"]}},
    }),
    # ================================================================== validation
    (Group("validation", "sales", 711, Style("georgia", "georgiab", bullet="-", dash=" – "), (
        S("sidebar", pdf(v1.sidebar(20, 160)), features=TWO, order=SIDEBAR_ORDER, controls=("two columns",)),
        S("uneven", pdf(halves(20, 0.66, right_first=True)), features=TWO, order=HALVES, controls=("uneven columns", "right column stored first")),
        S("three_lists", pdf(three_lists), edit=without("certifications"), controls=("three lists",), features={"columns": 3}),
        S("two_layouts", pdf(two_pages(halves(), "certifications", "languages")), order=("name", "contact", "summary", "experience", "education", "skills", "certifications", "languages"), features={"pages": 2, "columns": 2}, controls=("another layout on page 2",)),
        S("rows_narrow", pdf(dense_pair(4)), edit=without("certifications"), other=tuple(reversed(OTHER)), features=TWO, problems=(concrete("columns_mixed"),), consequences=MIXED),
        S("table_lines", pdf(period_table(True)), edit=without("certifications"), controls=("ruled table",), features={"tables": 1}),
        S("covered_by_bar", pdf(then(one_column, add(HIDDEN, 60, 805), shape(0, 790, W, 30, Color(0.1, 0.2, 0.4)))), problems=(risk("hidden_text"),)),
        S("banner", pdf(v1.dark_banner), edit=without("certifications"), features={"images": 1}, controls=("white text on a dark bar",)),
        S("tracked_name", pdf(tracked(2.4, "name", "heading")), controls=("letter spacing setting",)),
        S("justified", pdf(justified), controls=("justified text",)),
        S("lost_null", recoded(pdf(one_column), ligatures_as(0)), edit=both(with_line("experience", FI_WORDS, "bullet"), every("bullet", joined)), problems=(concrete("lost_characters"),), consequences=LOST_SIDE),
        S("ligatures", pdf(one_column), edit=both(with_line("experience", FI_WORDS, "bullet"), every("bullet", joined)), controls=("ligatures with a correct table",), consequences=("special_characters",)),
        S("scan_text", pdf(then(body("name", "contact", "summary", "experience"), next_page, scan("education", "skills"))), edit=SHORT, problems=(concrete("scanned_page"),), features={"pages": 2, "images": 1}),
        S("logos", pdf(then(one_column, small(card(["ACME"], (300, 120)), 480, 30, 70))), features={"images": 1}, controls=("logo",)),
    )), {
        "tracked_name": {"expect": {"TYP-003": ["pass"], "STR-001": ["pass"]}},
        "banner": {"expect": {"GRA-001": ["pass"], "HID-001": ["pass"]}},
        "table_lines": {"dates_first": True},
        "logos": {"expect": {"TEXT-002": ["pass"]}},
        "scan_text": {"page_kinds": ["text", "scan"]},
    }),
    (Group("validation", "social", 712, Style("cambria", "cambriab"), (
        S("word_table", word(v1.skills_table(), skip=("skills",)), DOCX, order=(*(n for n in HALVES if n != "skills"), "skills"), features={"tables": 1}, controls=("table",)),
        S("word_certificate", word(docx_picture(card(CERTIFICATE, frame=True), 6)), DOCX, features={"images": 1}),
        S("word_header", word(v1.header_text("contact"), skip=("contact",)), DOCX, problems=(risk("content_in_header"),), features={"header": True}),
        S("word_white", word(v1.extra_run(HIDDEN, grey=255)), DOCX, problems=(risk("hidden_text"),)),
        S("word_chart_text", word(), DOCX, problems=(concrete("text_in_graphics"),), package=v1.smart_art("Team lead since 2019", "Caseload of 25 families")),
    )), {
        "word_certificate": {"expect": {"GRA-001": ["unknown"]}, "checks": {"text_in_pictures": "unknown"}},
    }),
)  # fmt: skip


# ---------------------------------------------------------------------- the defect is in the file
def raw_text(name: str, data: bytes) -> str:
    """All text that a file holds, read without the engine."""
    if name.endswith(".pdf"):
        import pypdfium2

        return "\n".join(p.get_textpage().get_text_bounded() for p in pypdfium2.PdfDocument(data))
    import io
    import re
    import zipfile

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        parts = [z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml")]
    return re.sub(r"<[^>]+>", "", "\n".join(parts))


def defects_missing(label: dict[str, Any], data: bytes, other: tuple[str, ...]) -> list[str]:
    """Labelled problems whose sign is not in the file. Covering and pictures are checked by eye."""
    import re

    text, segments = raw_text(label["file"], data), label["segments"]
    joined_words = [
        w for s in segments for w in s.split() if any(x in w for x in LIGATURES.values())
    ]
    longest = max((len(w) for w in re.findall(r"[A-Za-z]+", text)), default=0)
    second = [i[:12] for i in other]
    signs = {
        "lost_characters": sum(w not in text and unicodedata.normalize("NFKC", w) not in text for w in joined_words) >= 3
        if label["file"].endswith(".pdf") else True,
        "wrong_encoding": not any(s in text for s in segments if sum(c.isalpha() for c in s) > 5),
        "letter_spacing": bool(re.search(r"(?:[A-Z] ){4,}", text)),
        "missing_spaces": longest >= 16,
        "columns_mixed": sum(any(x in line and not line.startswith(x) for x in second) for line in text.splitlines()) >= 4,
        "hidden_text": HIDDEN[:20] in text,
        "no_readable_text": not text.strip(),
        "scanned_page": not all(s in text for s in segments),
    }  # fmt: skip
    if other and "columns_mixed" in [p["key"] for p in label["problems"]]:
        # The right column begins inside lines that begin with the left column.
        words = {" ".join(o.split()[:2]) for o in other}
        signs["columns_mixed"] |= any(
            w in line and not line.startswith(w) for w in words for line in text.splitlines()
        )
    return [p["key"] for p in label["problems"] if not signs.get(p["key"], True)]


def label_order(label: dict[str, Any], spec: Spec) -> tuple[str, ...]:
    parts = ("name", "contact", *label["sections"])
    return tuple(n for n in spec.order or parts if n in parts)


# ---------------------------------------------------------------------- output
def make(group: Group, spec: Spec, extra: Extra) -> tuple[bytes, dict[str, Any]]:
    data, label = v1.make(group, spec)
    assert not (gone := defects_missing(label, data, spec.other)), (label["doc_id"], gone)
    if extra.get("dates_first"):  # the period stands left of the entry
        parts = v1.content(group.profile, group.index, group.style)
        items = flat(spec.edit(parts) if spec.edit else parts, *label_order(label, spec))
        for a, b in itertools.pairwise(range(len(items))):
            if (items[a].role, items[b].role) == ("title", "date") and items[a] in parts[
                "experience"
            ]:
                items[a], items[b] = items[b], items[a]
        label["segments"] = [i.text for i in items]
        extra = {k: v for k, v in extra.items() if k != "dates_first"}
    label |= {
        "expect": {},
        "checks": {},
        "page_kinds": None,
        "eligible": [],
        "unsupported": [],
        "limit": [],
    } | extra
    label["layout"] = not any(p.key in ("columns_mixed", "wrong_encoding") for p in spec.problems)
    label |= {"author": "agent", "human_reviewed": False}
    return data, label  # fmt: skip


def documents(split: str) -> list[tuple[bytes, dict[str, Any]]]:
    chosen = SET if split != "test" else __import__("document_analysis_test_split").SET
    out = []
    for group, extras in chosen:
        if group.split != split:
            continue
        unknown = extras.keys() - {d.name for d in group.documents}
        assert not unknown, unknown
        out += [make(group, spec, extras.get(spec.name, {})) for spec in group.documents]
    names = [label["doc_id"] for _, label in out]
    assert len(names) == len(set(names))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["development", "validation", "test"])
    split = parser.parse_args().split
    folder = OUT / split
    if (folder / "labels.json").exists():
        raise SystemExit(f"{folder} exists. Released data is never overwritten.")
    folder.mkdir(parents=True, exist_ok=True)
    labels = []
    for data, label in documents(split):
        (OUT / label["file"]).write_bytes(data)
        labels.append(label)
    text = json.dumps({"version": VERSION, "documents": labels}, indent=1, ensure_ascii=False)
    (folder / "labels.json").write_text(text + "\n", encoding="utf-8")
    print(split, len(labels))


if __name__ == "__main__":
    main()
