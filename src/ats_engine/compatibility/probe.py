"""File properties that the document parser does not report.

Runs in the parser's isolated worker, on the same file, right after parsing. It extracts no
text for the profile: it counts and locates. PDF: text render mode, fill colour against the
background, drawn paths, permissions, letters drawn over each other and, on pages without
text, rows of marks that look like lines of text. DOCX: text in parts that the parser does not read,
hidden or tiny runs, picture sizes. Nothing is executed or fetched.
"""

from __future__ import annotations

import ctypes
import math
import re
import statistics
import time
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

from pydantic import Field

from ats_engine.core.config import Settings
from ats_engine.domain.common import DomainModel, MediaType
from ats_engine.domain.document import BoundingBox, DocumentSource
from ats_engine.parsing.docx_parser import A, V, W
from ats_engine.parsing.service import DocumentParsingService

MC: Final = "http://schemas.openxmlformats.org/markup-compatibility/2006"
R: Final = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_EMU_PER_POINT: Final = 12_700
WP: Final = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_COPY_PERMISSION: Final = 1 << 4  # PDF 32000-1, table 22, bit 5
_MAX_OBJECTS: Final = 20_000  # per page
_MAX_AREAS: Final = 1_000  # filled shapes and pictures that can be a background
_MAX_ITEMS: Final = 200  # located observations per kind
RGB = tuple[int, int, int]
Box = tuple[float, float, float, float]  # left, bottom, right, top

# Look of a page without text. The page is drawn small, in grey, and never leaves the process.
_FEW_CHARS: Final = 80  # fewer native characters: same value as the parser's text layer
_LOOK_PAGES: Final = 20
_LOOK_PIXELS: Final = 1_300  # longer side; 10-point text is about 15 pixels high
_IMAGE_PIXELS: Final = 50_000_000  # larger pictures are not decoded
_STRIPS: Final = 6  # a scan may be slightly tilted: narrow strips keep the gaps between lines
_INK: Final = 60  # grey levels away from the paper
_PAPER: Final = 0.6  # photographs have no even background that fills most of the page
_ROW: Final = (3, 28)  # height of a line of text in pixels
_MARKS: Final = 3  # separate marks per strip and row
# Letters over letters
_MAX_CHARS: Final = 20_000  # per page
_CELL: Final = 12.0
_CELL_LETTERS: Final = 40  # normal text has about 10; more letters are not compared
_PAIRS: Final = 1_000  # enough to report
_LARGE: Final = 72.0  # points; larger letters are decoration
_SAME_LINE_SHARE: Final = 0.5  # neighbours on one line touch normally (kerning, italics)
_SIZE_RATIO: Final = 3.0  # a much larger letter is a background decoration
# Two columns without a gutter
_SAME_START: Final = 0.6  # points; both columns are set from exact positions
_COLUMN_REACH: Final = 100  # lines followed at once; the rest is a find of its own
_COLUMN_LINES: Final = 4  # by chance, words of running text start at one place in 1 or 2 lines
_SURE_LINES: Final = 6  # enough without wide spaces, which a justified column does not have
_SIDE_LETTERS: Final = 3  # per half; how long the halves are in general is judged by the rule
_WIDE_GAP: Final = 1.5  # of the usual space of the line; lines of a column end at different places
# Letters without a code
_TALL: Final = 0.4  # of the font size; hyphens and dots are lower
# Pictures beside text
_PICTURE_SHARE: Final = 0.01  # of the page; icons are smaller
_PICTURES: Final = 12  # per document
_PARTLY: Final = 0.25  # covered share of a passage; thin lines and borders stay below


class TextItem(DomainModel):
    """One piece of text that looks unusual. ``text`` stays inside the engine."""

    kind: str  # "invisible", "same_colour", "low_contrast", "tiny"
    text: str
    page_number: int | None = None
    bbox: BoundingBox | None = None
    contrast: float | None = None
    # DOCX: the paragraph the run belongs to and where the run starts in it, so that evidence
    # eligibility can find this run, and not another run with the same words.
    context: str | None = None
    offset: int | None = None


class PictureText(DomainModel):
    """How much a page without text looks like a page of text. No characters are recognised."""

    rows: int  # rows of small marks, one above the other
    ink_share: float  # share of everything drawn that belongs to such rows


class PagePicture(DomainModel):
    """The look of one picture on a page that has text of its own."""

    page_number: int | None = None  # None: DOCX
    page_share: float
    bbox: BoundingBox | None = None
    look: PictureText


class SideBySide(DomainModel):
    """Lines whose second half always starts at the same place: two columns without a gutter.

    ``lines`` holds the letters and digits of both halves. They stay inside the engine."""

    page_number: int
    bbox: BoundingBox
    lines: list[tuple[str, str]]


class BlankGlyphs(DomainModel):
    """Drawn letters whose character code is a space or no character at all."""

    page_number: int
    count: int
    bbox: BoundingBox  # of the first one


class GlyphOverlap(DomainModel):
    page_number: int
    letters: int  # pairs of letters of different texts that cover each other
    share: float  # the largest covered share of a letter
    bbox: BoundingBox


class FileProbe(DomainModel):
    available: bool = True
    encrypted: bool = False
    copy_allowed: bool = True
    path_counts: dict[int, int] = Field(default_factory=dict)  # page -> drawn paths
    nested_text_pages: list[int] = Field(default_factory=list)  # colour was not checked there
    unknown_background: list[int] = Field(default_factory=list)  # pages; 0 for a DOCX
    picture_text: dict[int, PictureText] = Field(default_factory=dict)  # pages without text
    overlaps: list[GlyphOverlap] = Field(default_factory=list)
    overlap_unchecked: list[int] = Field(default_factory=list)  # pages with too many letters
    items: list[TextItem] = Field(default_factory=list)
    item_totals: dict[str, int] = Field(default_factory=dict)  # kind -> characters
    # PDF text drawn first and then completely covered by an opaque filled shape
    # ("covered_by_shape") or a picture ("covered_by_picture"). Not used by compatibility rules.
    covered: list[TextItem] = Field(default_factory=list)
    # New in step 8.7. Only used by compatibility configurations from 1.2.0 on.
    partly_covered: list[TextItem] = Field(default_factory=list)  # by an opaque filled shape
    side_by_side: list[SideBySide] = Field(default_factory=list)
    blank_glyphs: list[BlankGlyphs] = Field(default_factory=list)
    pictures: list[PagePicture] = Field(default_factory=list)  # that may hold rows of text
    unread_parts: dict[str, int] = Field(default_factory=dict)  # DOCX part kind -> characters
    largest_image_ratio: float | None = None  # DOCX: share of the page area


def _luminance(rgb: RGB) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.04045 else float(((c + 0.055) / 1.055) ** 2.4)

    r, g, b = (channel(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: RGB, b: RGB) -> float:
    """WCAG 2 contrast ratio, 1 (same) to 21."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def probe(
    path: Path, media_type: MediaType, low_contrast: float, tiny: float, overlap: float = 0.1
) -> FileProbe:
    """Never fails: without a result the rules that need it are not evaluated."""
    try:
        if media_type is MediaType.PDF:
            return _pdf(path, low_contrast, overlap)
        return _docx(path, low_contrast, tiny)
    except Exception:  # an odd but parsed file must not lose its whole report
        return FileProbe(available=False)


def parse_and_probe(
    path: str,
    source_json: str,
    settings_json: str,
    low_contrast: float,
    tiny: float,
    overlap: float,
) -> tuple[str, str, float]:
    """Runs in the isolated process: the normal parse, then the probe of the same file.

    It is here and not beside the analyzer, so that the worker does not load the extraction.
    """
    settings = Settings.model_validate_json(settings_json)
    source = DocumentSource.model_validate_json(source_json)
    deadline = time.perf_counter() + settings.parse_timeout_seconds
    document = DocumentParsingService(settings).parse(
        Path(path), source, isolation="subprocess", deadline=deadline
    )
    start = time.perf_counter()
    found = probe(Path(path), source.media_type, low_contrast, tiny, overlap)
    took = (time.perf_counter() - start) * 1000
    return document.model_dump_json(), found.model_dump_json(), took


class _Items:
    def __init__(self) -> None:
        self.found: list[TextItem] = []
        self.totals: dict[str, int] = {}

    def add(self, item: TextItem) -> None:
        size = len("".join(item.text.split()))
        self.totals[item.kind] = self.totals.get(item.kind, 0) + size
        if len(self.found) < _MAX_ITEMS:
            self.found.append(item)


# ---------------------------------------------------------------------- PDF
def _fill(raw: Any, obj: Any) -> tuple[RGB, int] | None:
    parts = [ctypes.c_uint() for _ in range(4)]
    if not raw.FPDFPageObj_GetFillColor(obj.raw, *parts):
        return None
    r, g, b, alpha = (int(p.value) for p in parts)
    return (r, g, b), alpha


def _path_is_filled(raw: Any, obj: Any) -> bool:
    mode, stroke = ctypes.c_int(), ctypes.c_int()
    return bool(raw.FPDFPath_GetDrawMode(obj.raw, mode, stroke)) and mode.value != 0


def _text(raw: Any, obj: Any, textpage: Any) -> str:
    size = raw.FPDFTextObj_GetText(obj.raw, textpage.raw, None, 0)
    buffer = ctypes.create_string_buffer(max(size, 2))
    raw.FPDFTextObj_GetText(
        obj.raw, textpage.raw, ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ushort)), size
    )
    return buffer.raw[: max(0, size - 2)].decode("utf-16-le", errors="replace")


def text_rows(width: int, height: int, grey: bytes) -> PictureText:
    """Find rows that look like lines of text in a grey picture, one byte per pixel.

    Lines of text are many small marks next to each other, with empty space above and below.
    The result says nothing about what is written. Labels of a chart are rows too, but bars, lines
    and frames hold most of the ink there: ``ink_share`` tells the difference.
    """
    nothing = PictureText(rows=0, ink_share=0.0)
    counts = [grey.count(v) for v in range(256)]
    paper = max(range(256), key=counts.__getitem__)
    near = bytes(int(abs(v - paper) > _INK) for v in range(256))
    ink = grey.translate(near)
    total = ink.count(1)
    if not total or total > (1 - _PAPER) * len(ink):
        return nothing
    # An even background: most of the picture has nearly the same grey, as paper has.
    if sum(counts[max(0, paper - 12) : paper + 13]) < _PAPER * len(grey):
        return nothing
    step = width // _STRIPS
    rows, inside = [], 0
    for strip in range(_STRIPS):
        found, band_height, band_ink, strip_ink = 0, 0, 0, 0
        widest, marks = 0, set()
        for y in range(height + 1):
            line = ink[y * width + strip * step : y * width + (strip + 1) * step]
            here = line.count(b"\x00\x01") if y < height else 0
            if here >= _MARKS:
                band_height += 1
                widest = max(widest, here)
                band_ink += line.count(1)
                continue
            if _ROW[0] <= band_height <= _ROW[1]:
                found += 1
                strip_ink += band_ink
                marks.add(widest)
            band_height = band_ink = widest = 0
        if len(marks) < max(2, found / 5):
            continue  # nearly the same number of marks in every row: a pattern, not words
        rows.append(found)
        inside += strip_ink
    return PictureText(rows=max(rows, default=0), ink_share=round(inside / total, 4))


def _look(page: Any) -> PictureText:
    longest = max(page.get_size())
    bitmap = page.render(scale=min(1.5, _LOOK_PIXELS / longest), grayscale=True)
    try:
        image = bitmap.to_pil().convert("L")
        return text_rows(image.width, image.height, image.tobytes())
    finally:
        bitmap.close()


def _too_big(raw: Any, obj: Any) -> bool:
    w, h = ctypes.c_uint(), ctypes.c_uint()
    known = raw.FPDFImageObj_GetImagePixelSize(obj.raw, w, h)
    return not known or w.value * h.value > _IMAGE_PIXELS


def _letters(
    raw: Any, textpage: Any, total: int, starts: list[tuple[float, bool]]
) -> list[tuple[Box, float, str]]:
    """(outline box, baseline, letter) of every visible, upright letter or digit.

    ``starts`` receives the exact horizontal start of each letter, without its side bearing, and
    whether it begins a word."""
    out = []
    left, right, bottom, top = (ctypes.c_double() for _ in range(4))
    x, y = ctypes.c_double(), ctypes.c_double()
    for i in range(total):
        char = chr(raw.FPDFText_GetUnicode(textpage.raw, i))
        if not char.isalnum():  # accents, bullets and signs may lie over a letter
            continue
        obj = raw.FPDFText_GetTextObject(textpage.raw, i)
        if not obj or raw.FPDFTextObj_GetTextRenderMode(obj) == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
            continue
        if abs(math.sin(2 * raw.FPDFText_GetCharAngle(textpage.raw, i))) > 0.05:
            continue  # a slanted watermark has no meaningful box
        raw.FPDFText_GetCharBox(textpage.raw, i, left, right, bottom, top)
        raw.FPDFText_GetCharOrigin(textpage.raw, i, x, y)
        box = (left.value, bottom.value, right.value, top.value)
        if 0 < box[2] - box[0] < _LARGE and 0 < box[3] - box[1] < _LARGE:
            out.append((box, y.value, char))
            before = raw.FPDFText_GetUnicode(textpage.raw, i - 1) if i else 0x20
            starts.append((x.value, before in (0x0A, 0x0D, 0x20, 0xA0)))
    return out


def side_by_side(
    letters: list[tuple[Box, float, str]], starts: list[tuple[float, bool]]
) -> list[tuple[Box, list[tuple[str, str]]]]:
    """Neighbouring lines that all have a word starting at the same place inside the line.

    In running text the starts of words are spread evenly and all spaces of a line are alike. Four
    lines with one common start, half of them after a wide space, are two columns; so are six
    lines with any space (a justified left column ends at the gap). Whether they
    were read as one, and whether they are long enough for running text, is judged elsewhere."""
    rows: dict[int, list[int]] = {}
    for i in sorted(range(len(letters)), key=lambda i: -letters[i][1]):
        base = letters[i][1]
        last = letters[rows[len(rows) - 1][0]][1] if rows else None
        if last is not None and last - base < 1.5:
            rows[len(rows) - 1].append(i)
        else:
            rows[len(rows)] = [i]
    # start in steps of _SAME_START -> (place in the row, start, wide space before it)
    words: list[dict[int, tuple[int, float, bool]]] = []
    for row in rows.values():
        row.sort(key=starts.__getitem__)
        gaps = {
            k: letters[row[k]][0][0] - letters[row[k - 1]][0][2]
            for k in range(1, len(row))
            if starts[row[k]][1]
        }
        usual = statistics.median(gaps.values()) if gaps else 0.0
        words.append(
            {
                int(starts[row[k]][0] / _SAME_START): (
                    k,
                    starts[row[k]][0],
                    gap > _WIDE_GAP * usual,
                )
                for k, gap in gaps.items()
                if _SIDE_LETTERS <= k <= len(row) - _SIDE_LETTERS
            }
        )
    out = []
    first = 0
    while first < len(words):
        best: list[int] = []  # places of the split in the rows from ``first`` on
        for spot, (_, start, _) in words[first].items():
            places, wide = [], 0
            for n in range(first, min(len(words), first + _COLUMN_REACH)):
                near = [
                    v
                    for d in (0, -1, 1)
                    if (v := words[n].get(spot + d)) and abs(v[1] - start) <= _SAME_START
                ]
                pitch = letters[rows[n - 1][0]][1] - letters[rows[n][0]][1] if n > first else 0
                if not near or pitch > 30:
                    break
                places.append(near[0][0])
                wide += near[0][2]
            if len(places) > len(best) and (2 * wide >= len(places) or len(places) >= _SURE_LINES):
                best = places
        if len(best) < _COLUMN_LINES:
            first += 1
            continue
        lines, boxes = [], []
        for n, k in enumerate(best, start=first):
            text = [letters[i][2] for i in rows[n]]
            lines.append(("".join(text[:k]), "".join(text[k:])))
            boxes += [letters[i][0] for i in rows[n]]
        area = (
            min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes),
        )  # fmt: skip
        out.append((area, lines))
        first += len(best)
    return out


def _blank_glyphs(raw: Any, textpage: Any, total: int) -> list[Box]:
    """Boxes of glyphs with visible height, next to a letter, whose code is no visible character."""
    left, right, bottom, top = (ctypes.c_double() for _ in range(4))
    codes = [raw.FPDFText_GetUnicode(textpage.raw, i) for i in range(total)]

    def box(i: int) -> Box:
        raw.FPDFText_GetCharBox(textpage.raw, i, left, right, bottom, top)
        return left.value, bottom.value, right.value, top.value

    def touches(i: int, k: int, size: float) -> bool:
        if not 0 <= k < total or not chr(codes[k]).isalpha():
            return False
        a, b = box(min(i, k)), box(max(i, k))
        return -0.3 * size < b[0] - a[2] < 0.15 * size and abs(a[1] - b[1]) < size

    out, blanks = [], 0
    for i, code in enumerate(codes):
        if code not in (0, 0x20, 0xA0, 0xAD, 0xFFFE) or raw.FPDFText_IsGenerated(textpage.raw, i):
            continue
        obj = raw.FPDFText_GetTextObject(textpage.raw, i)
        if not obj or raw.FPDFTextObj_GetTextRenderMode(obj) == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
            continue
        blanks += 1
        size = raw.FPDFText_GetFontSize(textpage.raw, i)
        spot = box(i)
        if (
            spot[3] - spot[1] >= _TALL * size > 0
            and spot[2] - spot[0] > 0.1 * size
            and (touches(i, i - 1, size) or touches(i, i + 1, size))
        ):
            out.append(spot)
    # In some fonts every space has a box of full height: that says nothing about lost letters.
    return out if len(out) <= blanks / 2 or all(codes.count(c) == 0 for c in (0x20, 0xA0)) else []


def _picture(raw: Any, obj: Any, width: float) -> PictureText | None:
    """The look of one picture at the size that it has on the page. None: it cannot be decoded."""
    try:
        return picture_look(obj.get_bitmap(render=False).to_pil(), width)
    except Exception:
        return None


def picture_look(image: Any, width: float) -> PictureText:
    """``width``: of the picture on the page in points; 10-point text gets about 15 pixels."""
    wide = max(_STRIPS, min(_LOOK_PIXELS, round(1.5 * width)))
    size = (wide, max(1, min(4 * _LOOK_PIXELS, round(image.height * wide / image.width))))
    grey = image.convert("L").resize(size)
    edge = round(0.04 * min(size))  # a frame around the text holds most of the ink otherwise
    grey = grey.crop((edge, edge, size[0] - edge, size[1] - edge))
    return text_rows(grey.width, grey.height, grey.tobytes())


def covered_letters(letters: list[tuple[Box, float, str]], least: float) -> list[tuple[Box, float]]:
    """Pairs of letters of different texts that cover each other: common box and share.

    Not counted: neighbours on one line unless one covers half of the other, the same letter
    twice at one place (bold text, shadows) and letters behind much larger ones.
    """
    cells: dict[tuple[int, int], list[int]] = {}
    pairs: dict[tuple[int, int], tuple[Box, float]] = {}
    for i, (a, base, char) in enumerate(letters):
        if len(pairs) >= _PAIRS:
            break
        spots = [
            (cx, cy)
            for cx in range(int(a[0] // _CELL), int(a[2] // _CELL) + 1)
            for cy in range(int(a[1] // _CELL), int(a[3] // _CELL) + 1)
        ]
        for k in {k for spot in spots for k in cells.get(spot, ())}:
            b, other_base, other = letters[k]
            common = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
            if common[2] <= common[0] or common[3] <= common[1] or a == b:
                continue  # a == b: one drawn ligature that stands for several letters
            sizes = sorted(((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))
            heights = sorted((a[3] - a[1], b[3] - b[1]))
            share = (common[2] - common[0]) * (common[3] - common[1]) / sizes[0]
            same_line = abs(base - other_base) < 1
            if (
                share < (max(least, _SAME_LINE_SHARE) if same_line else least)
                or heights[1] > _SIZE_RATIO * heights[0]
                or (char == other and share >= _SAME_LINE_SHARE)
            ):
                continue
            pairs[k, i] = common, share
        for spot in spots:
            cell = cells.setdefault(spot, [])
            if len(cell) < _CELL_LETTERS:
                cell.append(i)
    return list(pairs.values())


def _pdf(path: Path, low_contrast: float, overlap: float) -> FileProbe:
    import pypdfium2  # type: ignore[import-untyped]
    from pypdfium2 import raw

    # Their colour at one point is not known without rendering.
    unclear = (raw.FPDF_PAGEOBJ_IMAGE, raw.FPDF_PAGEOBJ_SHADING, raw.FPDF_PAGEOBJ_FORM)
    items, paths, nested = _Items(), {}, []
    unsure: list[int] = []
    covered_text: list[TextItem] = []
    partly: list[TextItem] = []
    beside: list[SideBySide] = []
    blank: list[BlankGlyphs] = []
    small: list[PagePicture] = []
    looks: dict[int, PictureText] = {}
    overlaps: list[GlyphOverlap] = []
    unchecked: list[int] = []
    document = pypdfium2.PdfDocument(path)
    try:
        encrypted = raw.FPDF_GetSecurityHandlerRevision(document.raw) >= 0
        permissions = raw.FPDF_GetDocPermissions(document.raw)
        for number, page in enumerate(document, start=1):
            x_min, y_min, x_max, top = page.get_cropbox()
            page_area = max(1.0, (x_max - x_min) * (top - y_min))
            textpage = page.get_textpage()
            areas: list[tuple[tuple[float, ...], RGB | None]] = []  # None: a picture
            drawn: list[tuple[Box, str, BoundingBox]] = []  # text so far, for later coverings
            count, pictures, decodable = 0, 0, True
            for i, obj in enumerate(page.get_objects(max_depth=4)):
                if i >= _MAX_OBJECTS:
                    unsure.append(number)
                    break
                if obj.type == raw.FPDF_PAGEOBJ_PATH:
                    count += 1
                    fill = _fill(raw, obj)
                    if obj.level == 0 and fill and fill[1] > 127 and _path_is_filled(raw, obj):
                        areas.append((obj.get_bounds(), fill[0]))
                        if fill[1] == 255:
                            _cover(
                                obj.get_bounds(), drawn, "covered_by_shape", number, covered_text
                            )
                            _partly(_inside_clip(raw, obj), drawn, number, partly)
                elif obj.type in unclear:
                    if obj.type == raw.FPDF_PAGEOBJ_IMAGE:
                        pictures += 1
                        decodable = decodable and not _too_big(raw, obj)
                        if obj.level == 0 and len(small) < _PICTURES and not _too_big(raw, obj):
                            a, b, c, d = obj.get_bounds()
                            share = (c - a) * (d - b) / page_area
                            look = _picture(raw, obj, c - a) if share >= _PICTURE_SHARE else None
                            if look is not None:
                                small.append(
                                    PagePicture(
                                        page_number=number,
                                        page_share=round(min(1.0, share), 4),
                                        bbox=BoundingBox(
                                            x0=a - x_min, x1=c - x_min, top=top - d, bottom=top - b
                                        ),
                                        look=look,
                                    )
                                )
                    if obj.level == 0:
                        areas.append((obj.get_bounds(), None))
                        if obj.type == raw.FPDF_PAGEOBJ_IMAGE:
                            _cover(
                                obj.get_bounds(), drawn, "covered_by_picture", number, covered_text
                            )
                elif obj.type == raw.FPDF_PAGEOBJ_TEXT:
                    text = _text(raw, obj, textpage)
                    if not text.strip():
                        continue
                    # Positions inside a form are relative to the form.
                    if obj.level > 0 or len(areas) > _MAX_AREAS:
                        if number not in nested:
                            nested.append(number)
                        continue
                    left, bottom, right, upper = obj.get_bounds()
                    box = BoundingBox(
                        x0=left - x_min, x1=right - x_min, top=top - upper, bottom=top - bottom
                    )
                    mode = raw.FPDFTextObj_GetTextRenderMode(obj.raw)
                    if mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
                        items.add(
                            TextItem(kind="invisible", text=text, page_number=number, bbox=box)
                        )
                        continue
                    colour = _fill(raw, obj)
                    if len(drawn) < _MAX_AREAS:
                        drawn.append(((left, bottom, right, upper), text, box))
                    if colour is None or mode != raw.FPDF_TEXTRENDERMODE_FILL:
                        continue
                    x, y = (left + right) / 2, (bottom + upper) / 2
                    under = [c for (a, b, c2, d), c in areas if a <= x <= c2 and b <= y <= d]
                    background = under[-1] if under else (255, 255, 255)
                    if background is None:
                        unsure.append(number)  # on a picture: only rendering could tell
                        continue
                    ratio = contrast(colour[0], background)
                    kind = "same_colour" if ratio < 1.05 or colour[1] == 0 else "low_contrast"
                    if ratio < low_contrast or colour[1] == 0:
                        items.add(
                            TextItem(
                                kind=kind,
                                text=text,
                                page_number=number,
                                bbox=box,
                                contrast=round(ratio, 2),
                            )
                        )
            paths[number] = count
            chars = textpage.count_chars()
            if (
                chars < _FEW_CHARS
                and (count or pictures)
                and decodable
                and len(looks) < _LOOK_PAGES
            ):
                looks[number] = _look(page)
            if chars > _MAX_CHARS:
                unchecked.append(number)
            else:

                def around(
                    boxes: list[Box], left: float = x_min, upper: float = top
                ) -> BoundingBox:
                    return BoundingBox(
                        x0=min(b[0] for b in boxes) - left,
                        x1=max(b[2] for b in boxes) - left,
                        top=upper - max(b[3] for b in boxes),
                        bottom=upper - min(b[1] for b in boxes),
                    )

                starts: list[tuple[float, bool]] = []
                letters = _letters(raw, textpage, chars, starts)
                if covered := covered_letters(letters, overlap):
                    overlaps.append(
                        GlyphOverlap(
                            page_number=number,
                            letters=len(covered),
                            share=round(max(s for _, s in covered), 2),
                            bbox=around([b for b, _ in covered]),
                        )
                    )
                beside += [
                    SideBySide(page_number=number, bbox=around([area]), lines=lines)
                    for area, lines in side_by_side(letters, starts)
                ]
                if lost := _blank_glyphs(raw, textpage, chars):
                    blank.append(
                        BlankGlyphs(page_number=number, count=len(lost), bbox=around(lost[:1]))
                    )
            textpage.close()
            page.close()
    finally:
        document.close()
    return FileProbe(
        encrypted=encrypted,
        copy_allowed=not encrypted or bool(permissions & _COPY_PERMISSION),
        path_counts=paths,
        nested_text_pages=nested,
        unknown_background=sorted(set(unsure)),
        picture_text=looks,
        overlaps=overlaps,
        overlap_unchecked=unchecked,
        items=items.found,
        item_totals=items.totals,
        covered=covered_text[:_MAX_ITEMS],
        partly_covered=partly[:_MAX_ITEMS],
        side_by_side=beside[:_MAX_ITEMS],
        blank_glyphs=blank,
        pictures=small,
    )


def _inside_clip(raw: Any, obj: Any) -> Box:
    """The bounds of a shape, cut to the box of its clipping path: only that part is drawn."""
    left, bottom, right, top = obj.get_bounds()
    clip = raw.FPDFPageObj_GetClipPath(obj.raw)
    x, y = ctypes.c_float(), ctypes.c_float()
    for p in range(max(0, raw.FPDFClipPath_CountPaths(clip)) if clip else 0):
        points = []
        for s in range(min(100, max(0, raw.FPDFClipPath_CountPathSegments(clip, p)))):
            if raw.FPDFPathSegment_GetPoint(raw.FPDFClipPath_GetPathSegment(clip, p, s), x, y):
                points.append((x.value, y.value))
        if points:
            left, right = (
                max(left, min(a for a, _ in points)),
                min(right, max(a for a, _ in points)),
            )
            bottom, top = (
                max(bottom, min(b for _, b in points)),
                min(top, max(b for _, b in points)),
            )
    return left, bottom, right, top


def _partly(
    bounds: Box, drawn: list[tuple[Box, str, BoundingBox]], page: int, out: list[TextItem]
) -> None:
    """Text drawn earlier of which this shape hides a considerable part."""
    left, bottom, right, top = bounds
    if top - bottom < 3 or len(out) >= _MAX_ITEMS:
        return  # a line or a border
    seen = {id(i.bbox) for i in out}
    for (a, b, c, d), text, box in drawn:
        wide, high = min(right, c) - max(left, a), min(top, d) - max(bottom, b)
        if (
            wide > 0
            and high >= 0.5 * (d - b)
            and wide * high >= _PARTLY * (c - a) * (d - b)
            and id(box) not in seen
        ):
            out.append(TextItem(kind="partly_covered", text=text, page_number=page, bbox=box))


def _cover(
    bounds: tuple[float, ...],
    drawn: list[tuple[Box, str, BoundingBox]],
    kind: str,
    page: int,
    out: list[TextItem],
) -> None:
    """Text drawn earlier that lies completely under this shape or picture (1 point tolerance)."""
    left, bottom, right, top = bounds[:4]
    keep = []
    for (a, b, c, d), text, box in drawn:
        if left - 1 <= a and bottom - 1 <= b and c <= right + 1 and d <= top + 1:
            out.append(TextItem(kind=kind, text=text, page_number=page, bbox=box))
        else:
            keep.append(((a, b, c, d), text, box))
    drawn[:] = keep


_PARTS: Final = (
    (re.compile(r"^word/(?:footnotes|endnotes)\.xml$"), "footnotes or endnotes", W),
    (re.compile(r"^word/diagrams/data\d*\.xml$"), "SmartArt diagrams", A),
    (re.compile(r"^word/charts/chart\d*\.xml$"), "charts", A),
)
_BODY_RE: Final = re.compile(r"^word/(?:document|header\d*|footer\d*)\.xml$")
_OFF: Final = {"0", "false", "off", "none"}


def _root(archive: zipfile.ZipFile, name: str) -> Any:
    from lxml import etree  # type: ignore[import-untyped]

    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    return etree.fromstring(archive.read(name), parser)


def _text_of(root: Any, namespace: str) -> Iterator[str]:
    for el in root.iter(f"{{{namespace}}}t"):
        if el.text:
            yield el.text


def _value(properties: Any, tag: str, attribute: str = "val") -> str | None:
    """The attribute of a run property; "" when the property is there without one."""
    el = properties.find(f"{{{W}}}{tag}") if properties is not None else None
    return None if el is None else str(el.get(f"{{{W}}}{attribute}") or "")


def _rgb(value: str | None) -> RGB | None:
    if not value or not re.fullmatch(r"[0-9A-Fa-f]{6}", value):
        return None
    return int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16)


def _background(run: Any) -> RGB | None:
    """Shading of the run, its paragraph or its table cell. White when there is none."""
    node = run
    while node is not None:
        for properties in ("rPr", "pPr", "tcPr"):
            found = node.find(f"{{{W}}}{properties}")
            fill = _value(found, "shd", "fill")
            if fill and fill != "auto":
                return _rgb(fill)
        if node.tag == f"{{{W}}}txbxContent":
            return None  # the fill of a shape is not read
        if node.tag == f"{{{W}}}tbl" and _value(node.find(f"{{{W}}}tblPr"), "tblStyle"):
            return None  # a table style can colour its cells
        node = node.getparent()
    return 255, 255, 255


def _docx(path: Path, low_contrast: float, tiny: float) -> FileProbe:
    items = _Items()
    unread: dict[str, int] = {}
    largest = 0.0
    unsure = False
    pictures: list[PagePicture] = []
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        styles = {}
        if "word/styles.xml" in names:
            for style in _root(archive, "word/styles.xml").iter(f"{{{W}}}style"):
                styles[style.get(f"{{{W}}}styleId")] = style.find(f"{{{W}}}rPr")
        for name in names:
            for pattern, kind, namespace in _PARTS:
                if pattern.match(name):
                    size = sum(len(t.strip()) for t in _text_of(_root(archive, name), namespace))
                    if size:
                        unread[kind] = unread.get(kind, 0) + size
            if not _BODY_RE.match(name):
                continue
            root = _root(archive, name)
            for copy in list(root.iter(f"{{{MC}}}Fallback")):  # the same content for old programs
                copy.getparent().remove(copy)
            art = sum(len(el.get("string") or "") for el in root.iter(f"{{{V}}}textpath"))
            if art:
                unread["WordArt"] = unread.get("WordArt", 0) + art
            page = _page_area(root) if name == "word/document.xml" else None
            if page:
                for extent in root.iter(f"{{{WP}}}extent"):
                    holder = extent.getparent()
                    if (blip := next(holder.iter(f"{{{A}}}blip"), None)) is not None:
                        area = int(extent.get("cx", 0)) * int(extent.get("cy", 0))
                        largest = max(largest, min(1.0, area / page))
                        if area >= _PICTURE_SHARE * page and len(pictures) < _PICTURES:
                            wide = int(extent.get("cx", 0)) / _EMU_PER_POINT
                            if look := _docx_picture(archive, blip.get(f"{{{R}}}embed"), wide):
                                share = round(min(1.0, area / page), 4)
                                pictures.append(PagePicture(page_share=share, look=look))
            for run in root.iter(f"{{{W}}}r"):
                unsure |= _run(run, styles, items, low_contrast, tiny)
    return FileProbe(
        items=items.found,
        item_totals=items.totals,
        unread_parts=unread,
        unknown_background=[0] if unsure else [],
        largest_image_ratio=round(largest, 4),
        pictures=pictures,
    )


def _docx_picture(
    archive: zipfile.ZipFile, relation: str | None, width: float
) -> PictureText | None:
    """The look of an embedded picture. None: linked, too large or in a format without pixels."""
    from PIL import Image

    try:
        links = _root(archive, "word/_rels/document.xml.rels")
        target = next(el.get("Target") for el in links if el.get("Id") == relation)
        with archive.open(f"word/{target}") as data, Image.open(data) as image:
            if image.width * image.height > _IMAGE_PIXELS:
                return None
            return picture_look(image, width)
    except Exception:  # an unreadable picture is not judged
        return None


def _page_area(root: Any) -> int | None:
    size = next(root.iter(f"{{{W}}}pgSz"), None)
    if size is None:
        return None
    emu_per_twip = 635
    width, height = size.get(f"{{{W}}}w"), size.get(f"{{{W}}}h")
    return int(width) * int(height) * emu_per_twip**2 if width and height else None


def _run(run: Any, styles: dict[Any, Any], items: _Items, low: float, tiny: float) -> bool:
    """Whether the text has a colour of its own on a background that is not known."""
    text = "".join(el.text or "" for el in run.findall(f"{{{W}}}t"))
    if not text.strip():
        return False
    own = run.find(f"{{{W}}}rPr")
    paragraph = run.getparent()
    while paragraph is not None and paragraph.tag != f"{{{W}}}p":
        paragraph = paragraph.getparent()
    paragraph_style = _value(
        paragraph.find(f"{{{W}}}pPr") if paragraph is not None else None, "pStyle"
    )
    levels = [own, styles.get(_value(own, "rStyle")), styles.get(paragraph_style)]

    def setting(tag: str) -> str | None:
        return next((v for p in levels if (v := _value(p, tag)) is not None), None)

    context, offset = _paragraph_of(run, paragraph)
    vanish = setting("vanish")
    if vanish is not None and vanish not in _OFF:
        items.add(TextItem(kind="invisible", text=text, context=context, offset=offset))
        return False
    colour, background = _rgb(setting("color")), _background(run)
    if colour and background:
        ratio = contrast(colour, background)
        if ratio < low:
            kind = "same_colour" if ratio < 1.05 else "low_contrast"
            items.add(
                TextItem(
                    kind=kind,
                    text=text,
                    contrast=round(ratio, 2),
                    context=context,
                    offset=offset,
                )
            )
    size = setting("sz")  # half points
    if size and size.isdigit() and int(size) / 2 < tiny:
        items.add(TextItem(kind="tiny", text=text, context=context, offset=offset))
    return colour is not None and background is None


def _paragraph_of(run: Any, paragraph: Any) -> tuple[str | None, int | None]:
    """The text of the run's paragraph and the run's start in it."""
    if paragraph is None:
        return None, None
    before, found = [], False
    for el in paragraph.iter(f"{{{W}}}r"):
        if el is run:
            found = True
            break
        before.append("".join(t.text or "" for t in el.findall(f"{{{W}}}t")))
    whole = "".join(t.text or "" for t in paragraph.iter(f"{{{W}}}t"))
    return whole, len("".join(before)) if found else None
