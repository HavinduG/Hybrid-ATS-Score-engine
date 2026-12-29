"""Figures that say something about work. Everything else that is written in digits is left out."""

from __future__ import annotations

import re
from typing import Final

from ats_engine.domain.evidence import TextSpan
from ats_engine.domain.resume_strength import QuantityKind, StatedQuantity
from ats_engine.extraction.achievements import _NUM, _WORD_VALUES, _WORDNUM, _num
from ats_engine.extraction.dates import find_dates
from ats_engine.extraction.statements import _set

_N: Final = rf"(?:{_NUM}|\b(?:{_WORDNUM})\b)"
_PCT: Final = r"\s?(?:%|per ?cent\b)"
_TIME: Final = r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?)"
_MAG: Final = r"(?:\s?(?P<mag>k|m|mn|bn|million|billion|thousand)\b)?"
_CUR: Final = r"(?:[$€£]|\b(?:USD|EUR|GBP|LKR|AUD|SGD|Rs\.?))"
_CUR_AFTER: Final = r"(?:USD|EUR|GBP|LKR|dollars?|euros?|pounds?|rupees?|francs?)\b"
_BEFORE_AFTER_RE: Final = re.compile(
    rf"\bfrom\s+(?:(?:about|around|over|nearly)\s+)?(?P<a>{_N})(?P<x>[^.;\d]{{0,40}}?)\s+to\s+"
    rf"(?:(?:about|around|just|under|over|nearly)\s+)?(?P<b>{_N})(?P<p>{_PCT})?(?:\s*(?P<u>[a-z]+))?",
    re.I,
)
# "45 days instead of 80", "1.5 s before, 0.2 s after"
_NOW_THEN_RE: Final = re.compile(
    rf"(?P<b>{_N})(?P<x>{_PCT}|\s?[a-z]+)?,? (?:instead of|rather than|"
    rf"(?:down|up) from) (?P<a>{_N})"
    rf"(?:{_PCT}|\b)|(?P<a2>{_N})(?P<x2>{_PCT}|\s?[a-z]+)? before,? (?:and |but |now )?(?P<b2>{_N})"
    rf"(?:{_PCT}|\s?[a-z]+)? (?:after|now|since)\b",
    re.I,
)
_MONEY_RE: Final = re.compile(
    rf"{_CUR}\s?(?P<v>{_NUM}){_MAG}|(?P<v2>{_NUM}){_MAG.replace('mag', 'mag2')}\s?{_CUR_AFTER}",
    re.I,
)
_NUMBER_RE: Final = re.compile(
    rf"(?P<v>{_N})(?:(?P<p>{_PCT})|\+?[\s-]*(?P<u>[a-zA-Z²³][\w²³'-]*))?", re.I
)
# A label in front of the number makes it a name and no amount.
_LABEL_RE: Final = re.compile(
    r"(?:\b(?:rooms?|buildings?|floors?|extension|ext\.?|routes?|lines?|no\.?|numbers?|id|card|"
    r"licen[cs]e|registration|reg\.?|version|v|level|grade|gpa|cgpa|ielts|iso|bs|en|din|section|"
    r"phase|step|sprint|figure|page|chapter|class of|phone|tel\.?|mobile|call me on|aged|age|"
    r"ages|between|unit|zone|gate|platform|tier|type|model|chapter|top)\s*[:#]?\s?|[#/\-.:+@])$",
    re.I,
)
_MONEY_NOISE_RE: Final = re.compile(
    r"\b(?:salary|expectations?|notice period|per annum|wage|hourly rate|day rate|"
    r"rates? from|invoices? payable)\b",
    re.I,
)
_PERIOD_BEFORE_RE: Final = re.compile(
    r"\b(?:in|within|over|for|after|before|since|during|last|past|first|every|next|under|"
    r"across|than|the)\s+(?:the\s+)?(?:(?:last|past|first|about|around|only|just|nearly|next)\s+)*$",
    re.I,
)
_NOT_UNIT: Final = _set(
    "to of and in for per on at the a an or by with from out up times months month years year "
    "yrs yr am pm o'clock st nd rd th s"
    " january february march april may june july august september october november december"
    " jan feb mar apr jun jul aug sep sept oct nov dec"
)


def find_quantities(  # noqa: PLR0912 - one branch per way to write a figure
    text: str, base: int = 0
) -> list[StatedQuantity]:
    """Figures of one statement; ``base`` is its position in the CV."""
    out: list[StatedQuantity] = []
    if _MONEY_NOISE_RE.search(text):
        return out
    taken = [(m.start, m.end) for m in find_dates(text)]
    dates = list(taken)

    def free(a: int, b: int) -> bool:
        return not any(a < e and s < b for s, e in taken)

    def add(kind: QuantityKind, values: list[float], unit: str | None, a: int, b: int) -> None:
        taken.append((a, b))
        span = TextSpan(start=base + a, end=base + b)
        out.append(StatedQuantity(kind=kind, values=values, unit=unit, span=span))

    for m in _BEFORE_AFTER_RE.finditer(text):
        if any(m.start("a") < e and s < m.end("b") for s, e in dates) or _year(m["a"], m["b"]):
            taken.append(m.span())
            continue
        unit = "%" if m["p"] or re.match(_PCT, m["x"], re.I) else None
        unit = unit or next(iter(re.findall(r"[A-Za-z]+", m["x"])), None) or m["u"]
        add(QuantityKind.BEFORE_AFTER, [_num(m["a"]), _num(m["b"])], unit, *m.span())
    for m in _NOW_THEN_RE.finditer(text):
        if free(*m.span()):
            pair = [_num(m["a"] or m["a2"]), _num(m["b"] or m["b2"])]
            add(
                QuantityKind.BEFORE_AFTER,
                pair,
                (m["x"] or m["x2"] or "").strip() or None,
                *m.span(),
            )
    for m in _MONEY_RE.finditer(text):
        if free(*m.span()):
            # As written: "£1.2 million" is 1.2 with the unit "£ million".
            unit = " ".join(re.sub(r"[\d.,]*\d", " ", m.group()).split())
            add(QuantityKind.MONEY, [_num(m["v"] or m["v2"])], unit or None, *m.span())
    for m in _NUMBER_RE.finditer(text):
        before, unit = text[: m.start()], m["u"]
        if m["v"].isalpha() and text[m.end("v") : m.end("v") + 1] == "-":  # "two-factor login"
            continue
        if not free(*m.span("v")) or _LABEL_RE.search(before) or _is_name(before):
            continue
        if m["p"]:
            add(QuantityKind.PERCENTAGE, [_num(m["v"])], "%", *m.span())
            continue
        if rate := re.match(
            r"(?:a|an|per) (?:day|week|month|year|hour|shift)\b", text[m.start("u") :]
        ):
            unit = rate.group()  # "to 4 a year"
        if unit is None or unit.lower() in _NOT_UNIT or _year(m["v"]):
            continue
        if m["v"].isdigit() and len(m["v"]) > 6:  # an identifier, not an amount
            continue
        if re.fullmatch(_TIME, unit, re.I):
            again = re.match(r"\s*(?:a|per)\s+(?:week|month|year)\b", text[m.end() :], re.I)
            if _PERIOD_BEFORE_RE.search(before) or (again and unit.lower().startswith("day")):
                continue
            add(QuantityKind.TIME, [_num(m["v"])], unit, *m.span())
            continue
        add(QuantityKind.COUNT, [_num(m["v"])], unit, *m.span())
    return sorted(out, key=lambda q: q.span.start)


def is_word(text: str, quantity: StatedQuantity, base: int = 0) -> bool:
    """ "two banks": written as a word, usually a detail and no measurement."""
    written = text[quantity.span.start - base : quantity.span.end - base]
    return written.split()[0].split("-")[0].lower() in _WORD_VALUES


def _year(*values: str) -> bool:
    return all(re.fullmatch(r"(?:19|20)\d\d", v) for v in values)


def _is_name(before: str) -> bool:
    """ "Java 17", "PostgreSQL 16": a capitalised word that does not open the statement."""
    words = before.split()
    return (len(words) > 1 and words[-1][:1].isupper()) or (
        len(words) == 1 and any(c.isupper() for c in words[0][1:])
    )  # fmt: skip
