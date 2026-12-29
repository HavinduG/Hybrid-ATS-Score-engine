"""The test split of compatibility_v3. Written after the engine was finished, before it was run.

Ten careers, none of them in development or validation: a graduate, an experienced logistics
manager, a career changer, software, DevOps, finance, administration, sales, nursing, engineering.
Other people, fonts, layouts and sizes; part of the files is printed by a browser (another PDF
producer). Author and engine author are the same agent, so this is not an external test.
"""

from __future__ import annotations

from typing import Any

import generate_compatibility_dataset as v1
import generate_compatibility_diagnostic as v2
import generate_document_analysis_dataset as g
from generate_compatibility_dataset import (
    DOCX,
    HIDDEN,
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
    critical,
    every,
    flat,
    font,
    html,
    next_page,
    one_column,
    pdf,
    risk,
    scan,
    second_layer,
    spaced,
    then,
    without,
    word,
)
from generate_document_analysis_dataset import MIXED, card, joined, person, shape, small, with_line

g.PEOPLE |= {
    "logistics": person(
        "Henrike Abara", "henrike.abara",
        "Logistics manager with twenty years in warehousing and transport, used to three shifts and tight delivery windows.",
        [("Head of Logistics, Pellworth Beverages", "Jan 2012 - Present",
          ["Run two distribution centres with one hundred and forty employees.",
           "Cut empty truck journeys by a fifth with a new route plan.",
           "Moved forty thousand pallets to a new site while deliveries went on.",
           "Negotiated the contracts with nine freight companies."]),
         ("Warehouse Manager, Tarn Paper Mill", "Mar 2005 - Dec 2011",
          ["Introduced hand scanners and daily stock counts.",
           "Kept the site free of reportable accidents for four years."]),
         ("Transport Planner, Tarn Paper Mill", "Aug 2002 - Feb 2005",
          ["Planned the weekly routes of eighteen drivers."])],
        [("Diploma in Transport Management, Harrow Vale College", "2000 - 2002")],
        ["Route planning", "Warehouse layout", "Freight contracts", "Shift planning", "Forklift licence"],
    ),
    "finance": person(
        "Oskar Pemberton-Diallo", "oskar.pemberton",
        "Management accountant who closes the books on time and explains the numbers to people who do not read them every day.",
        [("Management Accountant, Bellhaven Shipping", "Nov 2019 - Present",
          ["Prepare the monthly accounts of four subsidiaries within six working days.",
           "Built a cash forecast that the board now uses for investment decisions.",
           "Found and corrected duplicate supplier payments of ninety thousand pounds."]),
         ("Accounts Assistant, Fennimore Foods", "Sep 2016 - Oct 2019",
          ["Matched bank statements and supplier invoices every day.",
           "Supported the external audit with documents and explanations."])],
        [("BA Accounting and Finance, Lakeshore State University", "2013 - 2016")],
        ["Month-end closing", "Cash flow forecasting", "Excel", "SAP", "Variance analysis"],
    ),
    "seller": person(
        "Yusra Mackintosh", "yusra.mackintosh",
        "Field sales representative for medical devices who prefers long customer relationships to quick wins.",
        [("Area Sales Representative, Corwen Medical", "May 2017 - Present",
          ["Look after sixty hospitals and practices in the north of the country.",
           "Won eleven new hospital accounts in the last two years.",
           "Demonstrate new devices to surgeons and theatre staff on site."]),
         ("Shop Supervisor, Penrose Outdoor", "Apr 2013 - Apr 2017",
          ["Led a team of seven and planned the weekly orders.",
           "Handled complaints that colleagues could not solve."])],
        [("HND Business, Westfield College", "2011 - 2013")],
        ["Account management", "Product demonstrations", "Tender documents", "Customer visits"],
    ),
}  # fmt: skip

OTHER = (
    "Repairs old bicycles for the neighbourhood workshop and teaches others how to do it safely.",
    "Sings in the town choir and keeps the archive with the sheet music of eighty years.",
    "Looks after the chess club for beginners and organises its small tournament every spring.",
    "Collects weather data for a national network with a station on the roof of the house.",
    "Translates letters for families who have just moved into the district.",
)
LANGUAGES = [Item("heading", "Languages"), Item("body", "English (fluent)"), Item("body", "Portuguese (native)")]  # fmt: skip
CERTIFICATES = [Item("heading", "Certifications"), Item("body", "First aid at work"), Item("body", "Fire safety officer")]  # fmt: skip


def more(**parts: Any) -> Any:
    return lambda old: {**old, **parts}


# ---------------------------------------------------------------------- layouts
def right_sidebar(side_first: bool, width: float = 170, tint: bool = True) -> v1.Draw:
    """The narrow column stands on the right, on a pale area."""

    def draw(c: Canvas, s: Spec) -> None:
        x = W - width - 30
        if tint:
            c.setFillColor(Color(0.93, 0.95, 0.93))
            c.rect(x - 14, 0, width + 44, H, stroke=0, fill=1)

        def side() -> None:
            Flow(c, s.style, x, width, 70).put(flat(s.parts, *(n for n in ("contact", "skills", "languages") if n in s.parts)))  # fmt: skip

        def main() -> None:
            names = (n for n in ("name", "summary", "experience", "education") if n in s.parts)
            Flow(c, s.style, 36, x - 70, 40).put(flat(s.parts, *names))

        for step in (side, main) if side_first else (main, side):
            step()

    return draw


MAIN_FIRST = ("name", "summary", "experience", "education", "contact", "skills", "languages")


def boxes(c: Canvas, s: Spec) -> None:
    """Summary and jobs in one column; below it two framed cards side by side."""
    y = Flow(c, s.style, 50, W - 100, 44).put(flat(s.parts, "name", "contact", "summary", "experience")).y + 16  # fmt: skip
    half = (W - 100 - 18) / 2
    c.setFillColor(Color(0.95, 0.93, 0.88))
    for i in (0, 1):
        c.roundRect(50 + i * (half + 18), H - y - 130, half, 130, 8, stroke=1, fill=1)
    for i, name in enumerate(("education", "skills")):
        Flow(c, s.style, 60 + i * (half + 18), half - 20, y).put(s.parts[name])


def narrow_pair(gap: float, size: float = 9.0, column: float = 236) -> v1.Draw:
    """A CV that ends with two paragraphs beside each other, a hair apart, stored line by line.

    The left one is justified by wider spaces between the words, so its lines end at the gap."""

    def draw(c: Canvas, s: Spec) -> None:
        y = Flow(c, s.style, 44, W - 88).put(flat(s.parts, "name", "contact", "education", "skills")).y + 30  # fmt: skip
        face = font(s.style.font)
        sides: list[list[tuple[str, bool]]] = []
        for texts in ([i.text for i in s.parts["experience"] if i.role == "bullet"], s.other):
            wrapped = [Flow._wrap(" ".join(texts), face, size, column)]
            sides.append([(line, n < len(w) - 1) for w in wrapped for n, line in enumerate(w)])
        c.setFont(face, size)
        for n in range(max(map(len, sides))):
            for k, side in enumerate(sides):
                if n >= len(side):
                    continue
                line, full = side[n]
                x, words = 44 + k * (column + gap), line.split()
                room = column - sum(c.stringWidth(w, face, size) for w in words)
                step = room / max(1, len(words) - 1) if full and k == 0 else size * 0.27
                for w in words:
                    c.drawString(x, H - y - n * 12, w)
                    x += c.stringWidth(w, face, size) + step

    return draw


PAIR = ("name", "contact", "education", "skills", "experience")


def skill_grid(c: Canvas, s: Spec) -> None:
    """Skills in three columns without lines, row after row: a list, not running text."""
    flow = Flow(c, s.style, 60, W - 120).put(flat(s.parts, *(n for n in s.parts if n != "skills")))
    flow.put(s.parts["skills"][:1])
    c.setFont(font(s.style.font), 9.5)
    for i, item in enumerate(s.parts["skills"][1:]):
        c.drawString(60 + (i % 3) * 160, H - flow.y - 14 - (i // 3) * 15, item.text)


def dates_right(c: Canvas, s: Spec) -> None:
    """Title left and period at the right margin of the same line."""
    flow = Flow(c, s.style, 60, W - 120)
    for i in s.items:
        if i.role == "date":
            c.setFont(font(s.style.font), 9.5)
            c.drawRightString(W - 60, H - flow.y, i.text)
        else:
            flow.put([i])


def stretched(space: float) -> v1.Draw:
    """Every line of running text with a little character spacing, as from a justifying program."""

    def draw(c: Canvas, s: Spec) -> None:
        flow, face = Flow(c, s.style, 58, W - 116), font(s.style.font)
        for i in s.items:
            if i.role not in ("body", "bullet"):
                flow.put([i])
                continue
            for line in Flow._wrap(i.text, face, 9.5, W - 170):
                flow.y += 13
                t = c.beginText(58, H - flow.y)
                t.setFont(face, 9.5)
                t.setCharSpace(space)
                t.textOut(line)
                t.setCharSpace(0)
                c.drawText(t)

    return draw


def initials(c: Canvas, s: Spec) -> None:
    """A large pale monogram behind the text and a thin frame: decoration."""
    c.setFillColor(Color(0.94, 0.94, 0.96))
    c.setFont(font(s.style.bold), 210)
    c.drawString(150, H - 420, "".join(w[0] for w in s.parts["name"][0].text.split()[:2]))
    c.setStrokeColor(Color(0.5, 0.5, 0.6))
    c.rect(24, 24, W - 48, H - 48, stroke=1, fill=0)
    one_column(c, s)


# ---------------------------------------------------------------------- broken text
def thirds(text: str) -> str:
    """Words of seven and more letters are cut after the fourth letter."""
    return " ".join(f"{w[:4]} {w[4:]}" if len(w) >= 7 and w.isalpha() else w for w in text.split())


def threes(text: str) -> str:
    """Always three words without the spaces between them."""
    w = text.split()
    return " ".join("".join(w[i : i + 3]) for i in range(0, len(w), 3))


def no_spaces(text: str) -> str:
    return "".join(text.split())


def reversed_alphabet(c: int) -> int:
    for first in (65, 97):
        if first <= c < first + 26:
            return 2 * first + 25 - c
    return c


# ---------------------------------------------------------------------- pictures
SKILL_PICTURE = ["Personal strengths", "Planning and organisation", "Calm in difficult situations", "Clear written reports",
                 "Willing to travel", "Languages: German, French and Turkish"]  # fmt: skip
REFERENCE = ["To whom it may concern", "I have worked with the applicant", "for six years and can recommend", "this person without hesitation.",
             "Reliable, friendly and precise.", "Director, Holm Survey Partners"]  # fmt: skip
LICENCE = ["National nursing register", "Registration number 00-0000", "Valid until 31 March 2027", "General care and surgery",
           "Issued by the regional office"]  # fmt: skip

S = Spec
OPEN = {"expect": {"GRA-001": ["unknown"]}, "checks": {"text_in_pictures": "unknown"}}
FINE = {"expect": {"GRA-001": ["pass"]}}
TWO = {"columns": 2}
FLEX = "<div style='display:flex;gap:9mm'><div style='width:115mm'>{summary}{experience}</div><div>{contact}{education}{skills}</div></div>"
FLEX_ORDER = ("name", "summary", "experience", "contact", "education", "skills")
WIDE_CSS = "h1{letter-spacing:4px}h2{letter-spacing:3px;text-transform:uppercase}"
ALL = "{name}{contact}{summary}{experience}{education}{skills}"
FI = with_line("experience", g.FI_WORDS, "bullet")


def group(profile: str, style: Style, *documents: Any) -> tuple[Group, dict[str, g.Extra]]:
    """Each document is a Spec, or a Spec with the extra label fields."""
    pairs = [d if isinstance(d, tuple) else (d, {}) for d in documents]
    specs = tuple(d for d, _ in pairs)
    return Group("test", profile, 0, style, specs), {d.name: x for d, x in pairs if x}


SET = (
    group("graduate", Style("verdana", "verdanab"),
        S("plain", pdf(one_column)),
        S("side_right", pdf(right_sidebar(side_first=True)), edit=more(languages=LANGUAGES), order=("name", "summary", "education", "contact", "skills", "languages"), features=TWO, controls=("column on the right, stored first",)),
        S("tracked", pdf(g.tracked(5, "heading")), controls=("letter spacing setting",)),
        (S("strengths_picture", pdf(then(one_column, small(card(SKILL_PICTURE), 60, 520, 270))), features={"images": 1}), OPEN),
        S("glued", pdf(one_column), edit=every("body", threes, "summary"), problems=(concrete("missing_spaces"),)),
        S("word_plain", word(), DOCX),
    ),
    group("logistics", Style("times", "timesbd"),
        S("boxes", pdf(boxes), features=TWO, controls=("cards side by side",)),
        S("narrow", pdf(narrow_pair(3)), other=OTHER, order=PAIR, edit=without("summary"), features=TWO, problems=(concrete("columns_mixed"),), consequences=MIXED),
        S("dates_right", pdf(dates_right), controls=("dates at the right margin",)),
        (S("covered", pdf(then(one_column, add(HIDDEN, 80, 770), shape(70, 755, 480, 24, Color(0.97, 0.97, 0.97)))), problems=(risk("hidden_text"),)), {"expect": {"HID-001": ["warning"]}}),
        S("lost_soft", g.recoded(pdf(one_column), g.ligatures_as(0xAD)), edit=g.both(FI, every("bullet", joined)), problems=(concrete("lost_characters"),), consequences=g.LOST_SIDE),
        S("word_note", word(), DOCX, problems=(concrete("text_in_notes"),), package=v1.footnote("Interim manager in Oslo from 2010 until 2011.")),
        S("two_pages", pdf(g.two_pages(one_column, "education", "skills")), features={"pages": 2}),
    ),
    group("changer", Style("trebuc", "trebucbd", bullet="-"),
        S("uneven", pdf(g.halves(16, 0.38)), order=g.HALVES, features=TWO, controls=("uneven columns",)),
        S("pieces", pdf(one_column), edit=g.both(every("bullet", thirds), every("body", thirds)), problems=(concrete("broken_words"),), consequences=("sections",)),
        S("monogram", pdf(initials), controls=("large letters behind the text",)),
        (S("portrait", pdf(then(one_column, small(v2.portrait(11), 490, 22, 60))), features={"images": 1}, controls=("photo",)), FINE),
        S("scan_second", pdf(then(g.body("name", "contact", "summary", "experience"), next_page, scan("education", "skills"))), problems=(concrete("scanned_page"),), features={"pages": 2, "images": 1}),
        S("word_table", word(v1.skills_table(), skip=("skills",)), DOCX, features={"tables": 1}, controls=("table",)),
    ),
    group("software", Style("segoeui", "segoeuib"),
        S("browser", html(ALL, WIDE_CSS), controls=("letter spacing by style sheet",)),
        S("browser_columns", html("{name}" + FLEX), order=FLEX_ORDER, features=TWO, controls=("two columns",)),
        S("typed", pdf(one_column), edit=every("heading", spaced), problems=(concrete("letter_spacing"),), consequences=("sections",)),
        S("shifted", g.recoded(pdf(one_column), g.shifted(11)), problems=(concrete("wrong_encoding"),), consequences=("sections", "contact_missing", "contact_unreadable", "lost_characters")),
        (S("chart", pdf(then(one_column, small(v2.line_chart(8), 60, 600, 250))), features={"images": 1}, controls=("chart",)), FINE),
        S("word_box", word(v1.text_box("skills"), skip=("skills",)), DOCX, problems=(risk("text_in_boxes"),), features={"text_boxes": True}),
    ),
    group("devops", Style("tahoma", "tahomabd"),
        S("coloured", pdf(g.coloured_sidebar), order=g.COLOURED, features=TWO, controls=("white text on a dark column",)),
        S("grid", pdf(skill_grid), order=("name", "contact", "summary", "experience", "education", "skills"), controls=("skills in a grid",)),
        S("narrow_dense", pdf(narrow_pair(2.5, size=8.6, column=228)), other=tuple(reversed(OTHER)), order=PAIR, edit=without("summary"), features=TWO, problems=(concrete("columns_mixed"),), consequences=MIXED),
        S("part_covered", pdf(then(one_column, shape(200, 160, 200, 40, Color(0.2, 0.5, 0.4)))), problems=(risk("overlap"),)),
        S("scan", pdf(scan("name", "contact", "summary", "experience", "education", "skills")), problems=(critical("no_readable_text"),), unavailable=("page 1",), features={"images": 1}),
        S("word_white", word(v1.extra_run(HIDDEN, grey=255)), DOCX, problems=(risk("hidden_text"),)),
    ),
    group("finance", Style("pala", "palab", dash=" – "),
        (S("ruled", pdf(g.period_table(True)), features={"tables": 1}, controls=("ruled table",)), {"dates_first": True}),
        S("justified", pdf(g.justified), controls=("justified text",)),
        S("doubled", pdf(then(one_column, second_layer(3))), problems=(concrete("duplicate_text"),), consequences=("overlap", "sections", "dates", "contact_unreadable", "contact_missing", "broken_words", "missing_spaces", "stored_order", "letter_spacing", "columns_mixed")),
        S("lost_blank", g.recoded(pdf(one_column), g.ligatures_as(32)), edit=g.both(FI, every("bullet", joined)), problems=(concrete("lost_characters"),), consequences=g.LOST_SIDE),
        (S("reference_picture", pdf(then(one_column, small(card(REFERENCE, (1000, 460), frame=True), 300, 590, 240))), features={"images": 1}), OPEN),
        S("word_header", word(v1.header_text("contact"), skip=("contact",)), DOCX, problems=(risk("content_in_header"),), features={"header": True}),
    ),
    group("office", Style("candara", "candarab"),
        S("side_right_later", pdf(right_sidebar(side_first=False, width=150, tint=False)), order=MAIN_FIRST, features=TWO, controls=("column on the right",)),
        S("stretched", pdf(stretched(0.4)), controls=("a little character spacing in every line",)),
        S("grades", pdf(one_column), edit=with_line("education", "Final grades: B A C A B, driving licence classes A B C E"), controls=("single letters",)),
        S("glued_bullets", pdf(one_column), edit=every("bullet", no_spaces), problems=(concrete("missing_spaces"),)),
        S("scan_two", pdf(then(scan("name", "contact", "summary", "experience"), next_page, scan("education", "skills"))), problems=(critical("no_readable_text"),), unavailable=("page 1", "page 2"), features={"pages": 2, "images": 2}),
        (S("word_reference", word(g.docx_picture(card(REFERENCE, (1000, 460)), 8)), DOCX, features={"images": 1}), OPEN),
    ),
    group("seller", Style("corbel", "corbelb"),
        S("rows_wide", pdf(g.lines_in_rows(20)), order=g.HALVES, features=TWO, controls=("columns stored line by line, clear space",)),
        S("narrow_right", pdf(narrow_pair(3.4, size=9.3, column=240)), other=OTHER[1:], order=PAIR, edit=without("summary"), features=TWO, problems=(concrete("columns_mixed"),), consequences=MIXED),
        S("marker", pdf(then(one_column, g.marked_and_underlined)), controls=("marker", "underline")),
        S("ligatures", pdf(one_column), edit=g.both(FI, every("bullet", joined)), controls=("ligatures with a correct table",), consequences=("special_characters",)),
        S("outlines", pdf(v1.as_outlines), problems=(critical("no_readable_text"),)),
        S("word_art", word(v1.word_art("Eleven new hospital accounts")), DOCX, problems=(concrete("text_in_graphics"),)),
    ),
    group("nurse", Style("constan", "constanb"),
        (S("licence_picture", pdf(then(one_column, small(card(LICENCE, (800, 420)), 320, 560, 210))), features={"images": 1}), OPEN),
        S("browser_table", html("{name}{contact}{summary}<table style='width:100%'><tr><td style='width:60%;vertical-align:top'>{experience}</td><td style='vertical-align:top;padding-left:8mm'>{education}{skills}</td></tr></table>"), order=("name", "contact", "summary", "experience", "education", "skills"), features=TWO, controls=("layout table",)),
        S("tracked_all", pdf(g.tracked(1.6, "name", "heading", "title")), controls=("letter spacing setting",)),
        S("typed_name", pdf(one_column), edit=g.both(every("name", spaced), every("heading", spaced)), problems=(concrete("letter_spacing"),), consequences=("sections",)),
        S("word_hidden", word(v1.extra_run(HIDDEN, hidden=True)), DOCX, problems=(risk("hidden_text"),)),
        S("word_columns", word(v1.two_column_section), DOCX, features=TWO, controls=("two columns",)),
    ),
    group("site", Style("BOOKOS", "BOOKOSB"),
        (S("periods", pdf(g.period_table(False)), controls=("unruled table",)), {"dates_first": True}),
        S("mirrored", g.recoded(pdf(one_column), reversed_alphabet), problems=(concrete("wrong_encoding"),), consequences=("sections", "contact_missing", "contact_unreadable", "lost_characters")),
        S("lost_null", g.recoded(pdf(one_column), g.ligatures_as(0)), edit=g.both(FI, every("bullet", joined)), problems=(concrete("lost_characters"),), consequences=g.LOST_SIDE),
        S("covered_by_bar", pdf(then(one_column, add(HIDDEN, 60, 812), shape(0, 798, W, 26, Color(0.5, 0.1, 0.1)))), problems=(risk("hidden_text"),)),
        (S("logos", pdf(then(one_column, small(card(["HOLM"], (260, 110)), 470, 28, 80), small(card(["CALDER"], (300, 110)), 470, 70, 80))), features={"images": 2}, controls=("logos",)), FINE),
        S("word_smart_art", word(), DOCX, problems=(concrete("text_in_graphics"),), package=v1.smart_art("Six bridges repaired", "Crews of up to forty people")),
        (S("word_photo", word(g.docx_picture(v2.portrait(5), 3.5)), DOCX, features={"images": 1}, controls=("photo",)), FINE),
    ),
)  # fmt: skip
